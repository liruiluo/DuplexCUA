# DuplexCUA 如何改 vLLM 和 SGLang 的 Scheduler

[论文 PDF](../DuplexCUA.pdf) · [引擎总览与训练回放](streaming-rollout-engine.zh-CN.md) · [项目首页](../README.md)

## 结论

**我会先改 vLLM 的同步调度路径。** 用户任务保留一条持续的策略输出。画面按墙钟采集，文字和进程消息独立到达。对有就绪输入的那条序列，停止发出新的普通解码步，处理已发出的结果，冻结可用观测，再将尚未计算的前缀尾部和新观测交给模型。空闲策略可以直接由事件唤醒。每个屏幕周期产生几个 token 取决于当时的负载。

选择 vLLM 的理由来自代码组织。它有统一的位置调度和向工作进程重送完整请求的路径。SGLang 也能实现相同语义，但需要同时处理解码批次、请求归属表和预填充准入。两端都需要改请求生命周期，单独调整 batch 大小解决不了问题。这里没有对两个框架的性能作排名。

本文是静态源码调研和改造设计。以下链接固定到 [vLLM fa2e5caf](https://github.com/vllm-project/vllm/tree/fa2e5caf21f46a94ebe991e8576902854cba4725) 和 [SGLang a79c000d](https://github.com/sgl-project/sglang/tree/a79c000d40c31e03dc9ce0a0616e003cf50fdb88)。所有标记为“新增”的消息、字段和函数均是设计建议。没有提交框架补丁、启动模型、运行实验或训练。

| 项目 | vLLM V1 | SGLang SRT |
| --- | --- | --- |
| 第一版入口 | `EngineCore.step`，同步调度 | `Scheduler.event_loop_normal` |
| 暂停位置 | 调度前筛掉有待接纳事件的请求，在结果回写时清掉在途工作 | 接收并分发事件后，在旧批合并和下一批选取之间取出目标行 |
| 正确性优先的恢复 | 以新的物理 ID 重建完整请求，重新进入等待队列 | 以新的物理 ID 重建 `Req`，走原生预填充准入 |
| 后续复用路径 | 复用经确认的块和混合状态，向 worker 重发完整前缀元数据 | 复用有完整状态的前缀，构造真实的多位置 `EXTEND` |
| 不宜直接复用 | 会丢掉段尾 token 的旧会话更新 | 有活动请求的会话追加、只有一个位置的批次转换 |
| 两端共同保留 | 逻辑输出游标、原始 ID、行为概率、草稿、动作解析器、作业与时间预算 | 与左侧完全相同 |

## 1. 把接纳时刻定义到可以实现的程度

![录屏在 200 ms 采集。第 80 个 token 确认后读取画面，期间到达的文字等下一次。](boundary.png)

### 1.1 时钟、冻结和首个受影响的 token

屏幕线程以单调时钟按绝对时点 `t0 + n / FPS` 采集，避免把图像处理耗时累加到下一次采集中。使用异步预处理和有界就绪队列。作业完成、日志和用户输入随时发布，不能等下一次屏幕时钟才交给调度器。每次调度前先处理已经送达的事件。没有新输入时继续解码，避免定期结束请求。策略选择等待时，事件、定时器或截止时间直接唤醒它。

| 时刻 | 在哪里记 | 何时可以改变策略 |
| --- | --- | --- |
| `u` 采集 | 屏幕线程、用户消息入口、执行器 | 只表明外部事件发生 |
| `r` 就绪 | 负责该请求的调度器已取得可消费的载荷或有效引用 | 可以阻止下次普通发射，尚无新 logits |
| `b` 接纳 | 旧工作已结算，调度器冻结有序事件 ID 和媒体内容 | 新批次固定，后来到达的消息排队 |
| `v` 可用 | 新前缀的最后位置已产生首个有效策略选择 | 这个选择的概率才以新证据为条件 |
| `e` 生效 | 执行器或可核验的桌面状态 | 可能远晚于 `v`，甚至没有任何外部动作 |

进一步记录媒体准备完成、IPC 入队、后端收到、模型计算开始和结果回传时间，才能分离传输、调度与模型耗时。跨机器没有共同单调时钟时，分别记录本地耗时和对应 ID，校准误差不可忽略时报告区间。不要把上游的准备时刻直接当作调度器的就绪时刻。

以图中 200 ms 的帧为例。204 ms 就绪，210 ms 接纳，250 ms 从读完画面的 logits 采样第 81 个 token。帧龄为 50 ms。文字在 236 ms 就绪，已经错过本批快照。等第 81 个 token 在 250 ms 确认，再读文字并在 270 ms 采样第 82 个。**最后一次预填充通常已经给出下一个 token 所需的 logits。** 这时若又执行一次普通解码，可能跳过一个采样位置或重复写入尾部。

### 1.2 一个请求的状态流转

下图的状态由新增的控制器维护。第一版在一个调度线程里串行改变同一请求的状态。媒体预处理、屏幕采集和后台进程可以并行。

```mermaid
flowchart TD
    D["持续生成"] -->|"无新输入"| D
    D -->|"就绪事件"| G["停止发射该序列的新步"]
    W["策略等待"] -->|"事件或计时器"| G
    G --> R["确认已发出的结果"]
    R -->|"仍有在途工作"| R
    R -->|"指令停止或任务结束"| E["结束并释放"]
    R -->|"可安全追加"| F["冻结输入批次"]
    F --> P["计算缺失尾部与新增观测"]
    P -->|"本批尚未读完"| P
    P -->|"最后位置有效"| Y["采样并记录一次"]
    Y -->|"有下一批"| G
    Y -->|"继续生成"| D
    Y -->|"策略选择等待"| W
    Y -->|"正常结束"| E
```

调度器按冻结时的快照选择最新的一帧，保留可靠消息的源内顺序，多个源用单调序号确定并列顺序。只合并尚未接纳的帧。冻结后，即便出现更新的帧，也要让这一批完成到首个可采样位置。这样持续输入时，预填充不会反复重启。硬停止和截止线有独立终止通道。第一版不根据屏幕内容或消息关键词决定该做什么。

### 1.3 必须跨物理请求保存的状态

| 新增记录 | 用途 |
| --- | --- |
| `episode_id, policy_version, segment_id` | 一个桌面、一份行为权重、一个逻辑上下文段。重建上下文另开段 |
| `backend_rid, epoch, issue_seq` | 定位一次物理请求及其中的调度步。旧结果不能写入新一代 |
| `source, event_id, source_seq, capture_ns, ready_ns` | 事件去重、源内排序和计时。外部事件绑定逻辑任务，跨代期间继续排队 |
| `accepted_ids, origin_spans, media_table, prefix_digest` | 保存精确 ID、展开位置、视觉网格、媒体身份和历史来源。摘要用于查错，不能替代原数据 |
| `state_len, outstanding_steps, pending_batch` | 区分已计算且可恢复的位置、未结算的发射及尚未读取完的观测 |
| `logical_output_index, parser_offset, dispatched_ops` | 分开跟踪策略采样、解析器字节和外部派发，防止重复效果 |
| `remaining_budget, sampling_state, grammar_state` | 续写时继承剩余长度、绝对截止时间、采样变换和语法进度 |

设 `L` 是所有已确认的模型位置，含更早的观测与输出。`c` 是确实能恢复到的完整模型状态长度，采用零基、右端开区间。`O` 是这次接纳的完整新输入。新前缀必须等于 `L + O`。需要实际计算的是 `L[c:] + O`。媒体偏移以 `len(L)` 为基准。只有确认的状态才允许复用，`c` 可以因为缓存回收或页边界而更小。

举例说，假设前缀共有 1,024 个已确认位置，最后一个是策略刚采样的 token 80，可靠状态覆盖 1,023 个。观测有 260 个位置，图像块前还有两个来源位置。新长度是 1,284，实际要计算 261 个位置，图像起点是 1,026。模型补算位置 1,023 时，解析器收到零个旧字节。若只能恢复前 1,008 个位置，需重算 276 个位置，图像起点仍为 1,026。

### 1.4 只在出现事件时让出生成权

以下为调度线程的协议伪代码。`commit_completed_steps` 同时处理结果乱序、终止、计时和输出幂等。`issue_read` 可以内部切成多次物理预填充。中间块不向策略交付任何新 token。

```python
def plan_one(sequence, clock):
    sequence.commit_completed_steps_in_order()
    if sequence.terminal_or_expired(clock):
        return close_and_fence(sequence)

    if sequence.read_in_progress:
        return continue_read_until_first_sample(sequence)

    if sequence.has_ready_events() or sequence.draining:
        sequence.block_new_decode = True
        if sequence.has_unresolved_work():
            return defer_this_sequence()
        batch = sequence.freeze_eligible_events(clock.now())
        if batch:
            return issue_read(sequence, batch)

    if sequence.waiting_for_event:
        return arm_wakeup(sequence)
    return issue_decode(sequence)
```

实际实现要把 `draining`、`block_new_decode` 在空批次或首个有效样本提交后清零，未完成的读入不能重复发射。若可靠事件已有积压但当前无法准入，应保留请求、记录等待或返回明确错误。显式停止优先。普通的事件让出不触发 EOS，不生成角色结束标记，也不会给用户发送一次假的结束通知。

## 2. vLLM V1 的具体修改

### 2.1 沿着请求实际经过的路径看

| 源码位置 | 当前行为 | 提议改动 |
| --- | --- | --- |
| [AsyncLLM 输入](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/engine/async_llm.py#L635-L720) 与 [CoreClient](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/engine/core_client.py#L1398-L1412) | 前端准备请求，经客户端发送给核心进程 | 新增 `append_observation`，传逻辑请求标识、事件序号、准备好的后缀及媒体引用。沿用初始请求的模型与处理器配置 |
| [EngineCoreRequestType](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/engine/__init__.py#L420-L434)、[反序列化](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/engine/core.py#L2373-L2411)、[分发](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/engine/core.py#L2065-L2093) | 输入线程区分消息，核心线程分发 | 增加独立的 `OBSERVE` 消息和反序列化。输入线程只校验、准备载荷和入队。核心线程是请求状态的唯一写入者 |
| [EngineCore.step](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/engine/core.py#L706-L735) | 调度、执行、必要时采样、结果回写 | 在下一次 `schedule` 选择请求前处理待接纳事件。在 `update_from_output` 结算后确认可恢复位置 |
| [Scheduler.schedule](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/core/sched/scheduler.py#L806-L818) 与 [运行队列](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/core/sched/scheduler.py#L886-L963) | 计算目标位置和已调度位置的差，在预算内分配新工作 | 在普通 decode 的发射点之前检查该请求的让出标记。未排空的暂时跳过，其他请求仍可入批 |
| [结果回写](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/core/sched/scheduler.py#L2737-L2761) 与 [停止判定](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/core/sched/scheduler.py#L3308-L3334) | 结算在途工作、旧结果、采样 ID 和终止原因 | 先完成合法结果的记账，再决定是否让出。真 EOS、错误或任务截止优先。内部让出不伪造长度停止 |
| [输出处理](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/engine/output_processor.py#L876-L923) | 根据请求状态创建输出并判断流式块边界 | 增加内部回执，和实际策略 token 分流。外部逻辑生成器继续存活，保留消费位置和未闭合动作 |

注意三个容易遗漏的接口。

- [多副本路由](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/engine/core_client.py#L1871-L1883)已有请求亲和映射。更新应送到当前拥有请求的核心进程。更换物理 ID 时显式迁移映射。旧代次的迟到推理结果应丢弃，改代期间新到的真实用户消息仍归属于原任务。
- [媒体接收缓存](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/engine/core.py#L1293-L1306)依赖输入线程的有序访问。新增消息必须走兼容的媒体物化路径，处理缓存缺失和重发，或在首版直接传可独立还原的数据。缺失的视觉特征不能只靠文本占位符继续。
- [现有重复请求入口](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/core/sched/scheduler.py#L3477-L3500)在活动请求上会排队。[停止处理](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/core/sched/scheduler.py#L3280-L3306)才消费后续块。[会话更新](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/core/sched/scheduler.py#L2153-L2207)会删除上一块的末 token，并改变该块的长度预算。若第 80 个 token 恰好是半个字符串末尾，直接套用这条路径就会改变第 81 个 token 的条件分布。保留原 API 行为，新增独立的事件分支即可。

### 2.2 先把“在途”查清楚

从 [调度后的计数更新](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/core/sched/scheduler.py#L2114-L2145) 可以看到，工作一旦发出，`num_computed_tokens` 和 `num_in_flight_tokens` 都会增长。后者在收到输出后才减少。异步调度还用 [输出占位数](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/core/sched/async_scheduler.py#L19-L62) 表示未来可能生成的 token。**调度器中名为 computed 的长度可能领先于已确认状态。**

举例，已确认前缀有 1,024 个位置，worker 的可恢复状态仅到 1,023。此时发出一个位置的计算，调度器计数可能已经变为 1,024，在途仍有 1。若本步正常完成并返回一个采样 token，则已确认前缀增长至 1,025，状态通常覆盖 1,024。此时才可按 1,025 给新观测定位。若遇停止符或拒绝采样，以上数量又会改变。

首版取同步 `step`、单一流水线阶段、无推测解码和外部 KV 传输。调度循环仍然批处理多个请求。检查普通步是否只剩已确认输入、无悬空输出、无未结算 worker 写入。用工作进程和请求状态的有效长度核对 `c`。即使计数相等，也要核实混合状态、媒体和位置对应同一个前缀。

异步版需另查 [step_with_batch_queue](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/engine/core.py#L768-L868) 和 [调度深度](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/config/scheduler.py#L300-L311)。可以先仅阻止目标序列提交下一步，让旧步按发射顺序正常完成。入队前已经发出的合法 token 属于旧前缀，要先交给轨迹和解析器。不能把它们重标成看过新帧。若要废弃尚未公开的结果，就必须能回滚所有状态并隔离迟到写入，不能只扔掉返回值。首版采用排空策略。

### 2.3 第一版怎样继续生成

**从完整前缀重建物理请求，按事件切换。** 这是调度器内的主动让出。没有新证据时，同一请求持续生成。即使初版重复计算较多，也能定位序列拼接错误。

1. 核心线程为目标请求记录 `yield_pending`。本次确认没有真实终止后，再冻结 `event_ids`、旧前缀、媒体布局和剩余预算。把已接收的策略 token 与行为概率保存在独立的轨迹记录中。
2. 新增 `yield_for_observation`。在调度器的安全修改点摘出旧请求，按照原有[等待队列分流](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/core/sched/scheduler.py#L3201-L3217)和[结果后统一移出、再入队](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/core/sched/scheduler.py#L2996-L3007)的原则保证只属于一个队列。不要在遍历 `running` 时就地插入新行。预留恢复所需的队列名额，先确认可恢复，再放弃旧状态。
3. 采用内部物理 ID `(episode, epoch+1)`。保留旧请求的工作进程清理和缓存引用释放路径，屏蔽物理请求结束对外部逻辑响应的影响。旧块只有在最后一个写入者退出后才可释放。[普通抢占](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/core/sched/scheduler.py#L2066-L2095)会释放块并清零进度，不能把它视作无损原地续写。
4. 新物理请求的提示使用 `L + O`。把旧策略输出折入后端提示时，训练日志仍保留它们的真实来源和原始概率。物理输出计数从零开始，全局剩余上限按逻辑采样数扣减。[停止判定](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/core/sched/utils.py#L98-L121)读取请求自身长度和输出数，需同步剩余预算。若预算为零则不应重新发起生成。
5. 通过原有准入路径进行前缀匹配、分配和预填充。先保留完整重算的正确性参照。开启复用时，依照[最长命中约束](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/request.py#L360-L379)为产生 logits 保留需要计算的位置。回放旧提示不能重放旧操作。首个新增样本从当前逻辑游标继续。
6. 向调用者返回按全局策略序号去重的增量。区分 `received`、`admitted`、`visible_at_sample(k)` 三种内部回执。只有最后一种可以表明这次采样已使用对应的证据。

这条路径保留一个外部流，但内部重建可能重新计算较长的输入。如果每次都起新请求，模型前缀越长，事件服务越慢。静态分析无法断言它能满足 5 FPS。

### 2.4 复用状态时还要动哪些代码

vLLM 在 [Request](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/request.py#L294-L351) 内分别维护提示、输出和完整 ID。把图片追加到 `prompt_token_ids` 尾部很容易把图片放到旧输出之前。物理重建或原地重排都应先构造规范顺序 `旧提示 → 已确认输出 → 新观测`，再区分提示区与下一段输出区。

| 位置 | 需要维持的不变量 |
| --- | --- |
| [媒体特征生成](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/engine/input_processor.py#L572-L606) 与 [占位符处理](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/multimodal/processing/processor.py#L2051-L2084) | 以展开后的旧序列长度平移增量媒体偏移一次。完整重算若已产生绝对位置，不再平移。对比处理后的旧 ID，防止文本回退改变代码 |
| [前缀哈希](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/request.py#L306-L321) 与 [KV 管理](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/core/kv_cache_manager.py#L391-L432) | 使用真实 token、媒体身份和模型配置生成合法缓存键。保留已证明有效的整块，重算受尾部或前瞻依赖影响的块。换权重后隔离缓存 |
| [视觉输入调度](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/core/sched/scheduler.py#L2356-L2429) 与 [编码器缓存](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/core/encoder_cache_manager.py#L204-L255) | 更新媒体列表、绝对区间和缺失的编码输入，走原有视觉预算与引用计数。若预算不足，延迟该批或缩小未接纳帧，禁止读半个媒体块就采样 |
| [NewRequestData](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/core/sched/output.py#L65-L97) 与 [重新准入](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/core/sched/scheduler.py#L1776-L1806) | 重新绑定时发送完整前缀、真实已计算长度、媒体布局与有效块表。若选择新建增量消息，须在 worker 侧实现相同的信息更新 |
| [GPUModelRunner](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/worker/gpu/model_runner.py#L1392-L1472) 与 [位置初始化](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/worker/gpu/model_states/default.py#L90-L121) | `add_requests` 会重建请求、媒体和采样状态。`update_requests` 主要处理计算长度与块表。只给后者多报几个 token 并不能更新输入、位置和采样历史 |
| [Qwen4 模型状态](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/models/qwen4_exp/nvidia/model.py#L904-L981) 与 [多模态模型类](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/models/qwen4_exp/nvidia/model.py#L1059-L1074) | 保留原始 ID、Gated DeltaNet、卷积及局部 token 历史等启用的状态。状态与页边界不一致时，退回更早检查点或从头重算 |

一种保守优化是在已排空的请求上保留其有效块持有关系，按新的物理布局回到 `WAITING`，再用完整 `NewRequestData` 重新绑定 worker。首先核对 [worker 删除旧行并加入新行](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/worker/gpu/model_runner.py#L1344-L1449) 对采样器、混合状态和媒体缓存的影响。物理行号不稳定，不能把它用作轨迹 ID。若旧行销毁也会清除必需状态，先实现状态迁移或重新计算。只有确认这些生命周期之后，才考虑新增原地 `append_suffix` 快速路径。

## 3. SGLang SRT 的具体修改

### 3.1 更新消息必须走对通道

在 [io_struct.py](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/io_struct.py#L1276-L1309) 附近新增 `TokenizedObservationReqInput`，带逻辑 ID、目标物理 ID、代次、事件序号、来源、时间、增量 ID、媒体描述和处理器版本。复用 [TokenizerManager 的多模态处理](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/tokenizer_manager.py#L1781-L1817)时，检查处理后的输入是否替换了传入 ID。前缀媒体和新增媒体要分开记，避免重复填充。

1. 在 [init_request_dispatcher](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler.py#L2216-L2232) 注册独立处理函数。事件进入 [ingest_requests](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler.py#L2633-L2668) 后只记入目标请求的队列，并标记需要让出。
2. 在 [RequestReceiver 的分类函数](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler_components/request_receiver.py#L378-L399) 将新类型放在所属任务的工作通道。该版本未列出的类型会落入控制通道。在 DP attention 下，工作请求和控制消息[可能采用不同的广播范围](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler_components/request_receiver.py#L225-L275)。仅添加处理函数有可能让部分 rank 在不同次序下处理观测。
3. 扩展[消息解包与媒体接收](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler_components/request_receiver.py#L282-L318)、共享内存引用与清理，使新类型有完整的媒体生命周期。用同一组 rank 确认事件 ID、前缀长度和顺序，再发起下一批。单副本首版可以暂不启用跨副本迁移。
4. 审查 [接收跳步逻辑](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler_components/request_receiver.py#L125-L145) 和 [SchedulerRecvSkipper](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler_components/recv_skipper.py#L13-L45)。第一版令 `scheduler_recv_interval` 为 1，让接收检查不被该优化跳过。每次循环检查队列与每次循环都做一次视觉预填充是两件不同的事。

[会话控制器](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/session/session_controller.py#L247-L278)会拒绝向仍有活动请求的流式会话直接追加。不要简单移除 `_inflight` 检查。它保护了尚未提交的上一轮输出和媒体记录。首版可以不用会话接口，独立管理逻辑响应和每次恢复使用的物理请求。

### 3.2 哪个位置取出需要读图的行

第一版选 [event_loop_normal](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler.py#L2456-L2489)。[循环选择入口](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler.py#L8067-L8081)还会考虑流水线、分离部署和重叠调度。要核实实际进入了这条路径。该循环依次接收消息、选择批次、执行、处理结果。上一次正常执行结果在下一轮选择前已经回写。

**建议的插入点在 [get_next_batch_to_run](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler.py#L5054-L5135) 合并、过滤上一批之后，选择新 prefill 或调用 `update_running_batch` 之前。** 原因是上一批刚做完预填充的行尚有可能从 `last_batch` 合回来。只在循环开头从 `running_batch` 删除会漏掉这一类请求。已经有分块预填充在进行的请求不在半个媒体块中途拆开，待最后一块返回首次采样后再接纳。

```python
# 插入点示意，前面沿用当前版本 last_batch 的合并和完成行过滤
targets = ready_rows_with_settled_results(running_batch, inbox)
if targets:
    snapshots = freeze_after_capacity_check(targets)
    running_batch.filter_batch(reqs_to_exclude=list(snapshots))
    running_batch.batch_is_full = False
    for old_req, snapshot in snapshots.items():
        park_or_retire_physical_row(old_req, snapshot)
        replacement = rebuild_req_from_exact_prefix(snapshot)
        enqueue_reserved_resume(replacement)
# 然后继续原有的 get_new_batch_prefill / update_running_batch
```

这段伪代码中 `filter_batch` 已存在，其他业务函数为新增。要把摘出与重入设计成一次可恢复的操作。

- [ScheduleBatch.filter_batch](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/schedule_batch.py#L1839-L1897)维护批次中与行相关的张量。直接修改 `batch.reqs` 会留下失配的索引。先保存旧行所需的值，再过滤。
- [请求归属表](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler.py#L5871-L5886)另外维护 `running_reqs`、`waiting_queue`、`chunked_reqs` 等集合。不能只移除批次行。用统一的移动或释放操作确保同一物理行只属于一个集合。若要长期停放，需要把新集合纳入查找、超时、取消和一致性核对。
- [RequestRetirer.release](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler_components/request_retirer.py#L97-L118) 会处理归属、采样参数池和缓存。复用它前要分开物理行退出与逻辑回复结束。内存回收走单一所有者，不能又手动释放相同槽位。[retract](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler_components/request_retirer.py#L120-L160)会触发[重置](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/req.py#L1530-L1562)，这不能代替保存完整的续写信息。
- [原队列入口](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler.py#L4564-L4596)含队列长度和优先级检查。恢复请求必须获得准入名额，或者有明确的退回状态。若先释放旧行再因排队上限拒绝新行，活动任务会丢失。第一版把名额从旧物理行交接给新行，仍按等待时间进行公平调度。

### 3.3 重建输入，避免把画面插到已生成的代码前面

这是两套实现中最容易写错的一处。假设原提示为 `P`，模型已输出 `Y`，屏幕更新为 `O`。[Req.refresh_fill_ids](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/req.py#L1129-L1159) 按 `origin_input_ids + output_ids` 重建全序列。仅将 `O` 追加到 `origin_input_ids` 末尾会得到 `P + O + Y`。旧代码相当于提前看到了未来的画面。

推荐先建立新物理 `Req`，其输入是 `P + Y + O`，新局部输出为空，旧输出在独立的策略轨迹中保留。对新对象重置内部填充缓存，重建填充前后的 ID 映射，延续逻辑采样预算和语法状态。不要让旧请求的 `send_token_offset` 指向新请求的空输出。若采用原地追加，则必须改写所有依赖“提示加输出”假设的读写点，并提供逻辑输出投影。

新画面进入 [原生多模态填充流程](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler.py#L4153-L4223)。若处理的是局部媒体坐标，可以参考 [adjust_mm_offsets](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/session/session_controller.py#L716-L733) 平移偏移和 [Req 的媒体续接逻辑](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/req.py#L1032-L1068) 补齐两段媒体之间的文字位置。若输入已经是完整前缀，禁止再次平移。[位置重算函数](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler.py#L3748-L3763)发现已有位置表时会提前返回。不能把长度已过期的位置表留给新前缀。

### 3.4 走真正的多位置 EXTEND

| 步骤 | 现有入口 | 需要补充的约束 |
| --- | --- | --- |
| 生成填充序列 | [init_next_round_input](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/req.py#L1149-L1188) | 确认完整的 `P + Y + O`，处理本次缓存匹配和写时复制。不要假设所有已采样 ID 都有可用状态 |
| 做预算与准入 | [调度调用](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler.py#L5623-L5655)、[PrefillAdder.add_one_req](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler_components/prefill_admission.py#L1277-L1316) | 接入现有的 token、页、混合状态和并发预算。不能在已有槽位之外再重复占一套 |
| 构造批次 | [构建新批](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler.py#L5747-L5774)、[prepare_for_extend](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/schedule_batch.py#L956-L990) | 实际 `prefix_len` 来自可复用状态，`extend_end` 来自本块末端，二者之差为本次计算位置数。递归状态与前缀长度必须一致 |
| 提交结果 | [prefill 结果处理](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler_components/batch_result_processor.py#L482-L562)、[decode 结果处理](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler_components/batch_result_processor.py#L1391-L1446) | 中间块没有策略输出。最后一块的采样与普通解码统一进入逻辑输出记录，不能只监听 decode |
| 对外发出 | [输出游标](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler_components/output_streamer.py#L592-L644) | 按逻辑策略序号对齐新 ID、概率和字节。外部回复不因物理重绑重复输出、补结束符或遗漏样本 |

[convert_decode_to_extend](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/schedule_batch.py#L1536-L1569) 的名称看似匹配，但其用途是将现有每行一次 decode 视作一个位置的 extend，方便不同 DP rank 统一执行。它不会凭空增加一整块视觉输入。图中若需要 261 个位置，就要让 `prepare_for_extend` 接到真实的多位置输入。

### 3.5 恢复 overlap 时的两个风险

[重叠循环](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler.py#L2493-L2554)允许当前批先发射、上一批结果后处理。请求已经进入 `inflight_steps` 时修改原地数组，可能污染旧批次处理。保守做法是在 [should_process_last_batch_early](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler.py#L2558-L2582) 附近增加跨 rank 一致的判断。上一批含有待让出的请求时，先处理旧批，再决定是否提取目标行。该分支若需要等待整个批次，其他请求也可能受影响，必须记录额外等待。

另一个风险来自 [提前输出](https://github.com/sgl-project/sglang/blob/a79c000d40c31e03dc9ce0a0616e003cf50fdb88/python/sglang/srt/managers/scheduler_components/batch_result_processor.py#L1208-L1221)。特定推测解码路径可以先提交流式 token，后处理 KV 和混合状态。看到前端字节并不意味着后端能马上释放该行。恢复这类优化时，分别维护“输出已确认”和“状态已安全回收”两个条件。由 `result.output_emitted` 等已有信号防止重复提交，最终仍须等待资源结算。

## 4. 哪些问题会让结果看起来对，训练却错了

### 4.1 两条轨迹有同一份最终文本，也可能是不同的策略

假设第 80 个 token 后接入一帧，随后策略发出 `top`。在同一次逻辑响应中，若把 `top` 拼回普通助手消息，画面被移动到整段代码之前或之后，训练器就会看到不同的条件分布。首版明确记录每个样本前已可用的 `event_ids`、上下文段、策略序号、实际 ID、行为概率、模型版本、视觉位置和采样约束。

vLLM [输出端的会话更新](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/engine/output_processor.py#L261-L278) 和 [调度端的提示拼接](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/v1/core/sched/scheduler.py#L2172-L2203) 在这个提交有不同的历史处理逻辑。前者会合入后续提示，后者还会折入保留的历史输出。不能仅从前端最终返回的 `prompt_token_ids` 推断实际策略前缀。SGLang 也应对比 `origin_input_ids`、展开后的填充序列、逻辑输出和媒体范围。

| 需要判断 | 正确处理 |
| --- | --- |
| 接纳前已经生成的旧代码 | 只在原始采样位置计一次损失，恢复时作为历史使用 |
| 强制插入的文字、帧、媒体占位符与标签 | 对策略目标权重为零，继续参加条件计算 |
| 读完新输入后的首个样本 | 用观测末位置的 logits 预测，目标权重为一 |
| 内部让出与真实结束 | 让出没有策略 token。模型自己采到的合法结束 token 按原始分布记录 |
| 同权重下的概率核对 | 先恢复实际采样变换。尤其注意 [vLLM 默认的原始概率](https://github.com/vllm-project/vllm/blob/fa2e5caf21f46a94ebe991e8576902854cba4725/vllm/config/model.py#L330-L339)、语法约束、重复惩罚、历史长度和温度 |
| 旧代次回传 | 按发射序号完成旧工作后再交接。已经确认过的旧结果幂等忽略，迟到写入不能覆盖新状态 |

### 4.2 两条并行任务的反例

设请求 A 正写代码，B 做静态问答。A 的画面就绪时，A 和 B 恰好在同一批中。第一版等待这批结果正常完成，将 A 的输出收好，再处理 A 的观测。B 仍有资格进入下一批。若实现调用全引擎暂停，B 也会停住。若直接从 A、B 的联合张量删除一行，旧结果的行号就可能指向另一条请求。所有回传都要依靠发射时冻结的行到请求映射。不能查当前批次的行号来归属旧响应。

在异步调度里还有第三种情况。A 的第 80 步尚未回传，第 81 步已经发出，随后才收到事件。若两步都被正常接受，事件最早影响第 82 步。论文的第 81 步示例明确限定为只有一步在途。要声称更早生效必须能证明旧步没有向外提交，且原生状态能完整回退。

### 4.3 错误与丢失应当对训练可见

- **超载。** 记录所有已采集但未接纳的帧、被合并的帧和排队时间。报告接纳率、整个任务完成率与帧龄分布。仅统计被处理帧的低延迟会隐藏大量丢帧。
- **消息积压。** 用户和作业回执用可靠队列，日志限制投入的字节数并提供可查询偏移。已冻结批次必须可追溯。超出上下文时走明确的重建或错误流程，不能静默忽略用户输入。
- **提交与重试。** 解析器跨让出保留语法及字节状态。后台操作采用稳定的操作 ID，已知成功的操作不重放。确认丢失的外部效果先核对实际桌面，不能保证的情况标成未知。
- **截止与取消。** 任务截止时以当时的产物验收。截止后回来的结果不能贡献按时奖励。区分环境超时和调度器内部错误，报告失败轨迹数量，避免只留下成功样本。
- **状态丢失。** 计算进程丢失后按同一策略版本和完整历史重建。若换了权重或媒体不可恢复，就无法宣称在做同一行为策略的精确继续。记录受影响的轨迹，另行诊断。

## 5. 工程实施顺序

下面是未来的开发和验证清单。本文只完成了设计和源码核对。

| 顺序 | 实施范围 | 进入下一步前应能说明什么 |
| --- | --- | --- |
| 1 | 固定 Qwen、处理器和采样配置，定义 `L`、`O`、源掩码与逻辑输出 | 任意策略 token 对应哪些事件、位置、历史和行为概率 |
| 2 | vLLM 同步调度，只插入文字，由事件触发内部让出和完整重绑 | 无事件时连续生成。插入后保留最后一个旧 ID，输出无重复，其他请求仍可调度 |
| 3 | 增加带来源的屏幕单帧、原生位置和异步作业回执 | 文本和图像在不同时间到达，能够独立接入。相同历史的首个有效样本分布可重建 |
| 4 | 逐步启用缓存命中、精确状态复用和有限的在途重叠 | 每一项优化单独对齐可恢复长度、媒体、首个样本概率和资源释放 |
| 5 | 用同一套接口和轨迹规范接 SGLang 的普通循环 | 能区分框架差异、采集差异和策略差异。第二套后端无需阻塞第一套训练接口的开发 |
| 6 | 交给自定义 verl AgentLoop，确定真实计时与校准计时的边界 | 行为权重固定，同一时钟下重建完整条件分布，任务按实际截止状态评分 |

**这次选型的关键取舍**　最值得先实现的是事件到达时在引擎内部停止对目标请求继续发射，完整保留旧输出，再用新前缀恢复。这个改动可以先和昂贵的全量重算配合，单独验证语义。什么时候需要原地更新 worker、什么时候需要强行回滚已经发出的步，应由后续真实的等待时间和状态复用成本决定。
