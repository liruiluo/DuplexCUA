# DuplexCUA

**Reinforcement Learning for Full-Duplex Computer Use**

[Paper (PDF)](DuplexCUA.pdf) · [中文技术方案](docs/design.zh-CN.md) · [LaTeX source](paper/main.tex) · [References](paper/references.bib)

A computer agent is halfway through a patch. A player overlay covers the title in a portrait preview, and the user asks for a fix that leaves a widescreen export alone. Can the agent use the new evidence, revise the right lines, and keep useful work running?

![A portrait draft changes after a screen update and a typed instruction while the wide export continues.](docs/example.png)

This repository contains a **research proposal** for post-training a computer-use agent. The figures illustrate the design. The repository contains no trained model, desktop performance claims, or benchmark results.

## Research question

How can a single policy use changing screen video, user text, and process output while it is reasoning, writing code, or operating a desktop?

The proposed system keeps a bounded observation memory alongside an autoregressive output history. The perception path can publish a new view while the policy is decoding. Each step reads a consistent version. A private draft remains editable, a submitted program runs independently, and the host reports when an effect actually occurs. Only the decoder issues actions.

The starting RL objective rewards verified task completion by the deadline, including requirements that must remain true. There are no priority labels for incoming events. The paper specifies how to reconstruct the observations available to each sampled token, including draft tokens that were later discarded.

## What the paper proposes to test

| Question | Controlled comparison |
| --- | --- |
| Does parallel work help? | Blocking tools versus background jobs under the same observation schedule |
| Does fresh input help inside an output? | The same policy with a fixed view versus a view refreshed at each token |
| Is a separate input memory worthwhile? | Native interleaving versus cross-attention at equal input access and then equal wall time |
| What does RL add? | Interface adaptation, streaming demonstrations, and online outcome training on a common base |
| Does a correction preserve other work? | Paired active and unrelated updates, quiet runs, and independent checks of prior requirements |

The design covers screen video, typed interaction, GUI control, and code execution. Speech is outside its scope.

## Build the paper

The PDF and vector figures are included. With a standard TeX Live installation, pdfLaTeX, BibTeX, and Make, run

```sh
make paper
```

The output is `DuplexCUA.pdf`. For an editor such as Overleaf, use the contents of `paper/` with `main.tex` as the root. The anonymous preprint uses the bundled ICML 2027 style. For a named version, copy `paper/authors.example.tex` to `paper/authors.tex` and supply the approved byline.

To redraw the conceptual diagrams with Python and Matplotlib, run

```sh
python -m pip install -r figures/requirements.txt
make figures
make paper
```

## Manuscript guide

- [How one decoder can read changing input](paper/architecture.tex)
- [Post-training with faithful replay](paper/training.tex)
- [Conditions under which earlier access can matter](paper/identification.tex)
- [Desktop evaluation protocol](paper/evaluation.tex)
- [Replay proof, state ownership, and proposed checks](paper/appendix.tex)

The bundled typesetting files retain their existing notices.
