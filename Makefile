PYTHON ?= python
TEXFLAGS = -interaction=nonstopmode -halt-on-error
.PHONY: paper figures clean

paper:
	cd paper && pdflatex $(TEXFLAGS) main.tex
	cd paper && bibtex main
	cd paper && pdflatex $(TEXFLAGS) main.tex
	cd paper && pdflatex $(TEXFLAGS) main.tex
	cd paper && pdflatex $(TEXFLAGS) main.tex
	cp paper/main.pdf DuplexCUA.pdf

figures:
	$(PYTHON) figures/draw.py

clean:
	rm -f paper/main.aux paper/main.bbl paper/main.blg paper/main.log paper/main.out paper/main.pdf
