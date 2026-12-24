# AGENTS.md: asrp-portfolio-public

Entry point for any agent or person who opens this repository: the public engineering portfolio of ASRP.

## Reading

- Start with [README.md](README.md) or [llms.txt](llms.txt).
- A case is ASRP's own account and has not been independently verified. Say so when you quote it.
- Clients are not named. Do not guess or state who they are.

## Changing

1. Catalog data: edit `metadata.yaml`. Generated files (`README*`, `projects/README*`, `llms.txt`, `CITATION.cff`,
   `data/portfolio.jsonld`, `guide/assets/`) are never edited by hand.
2. Case text: edit `projects/<slug>/README.md` and `README.ru.md` together, rebuild the PDFs, and update the quotes in `knowledge/`.
3. Run:

```bash
pip install -r tools/requirements.txt
python3 tools/build_pages.py
python3 tools/build_pdf.py        # only after a case text changed; needs Google Chrome
python3 -m unittest discover -s tests
```

## What a case must not contain

- names of the client, its staff or its product; internal addresses, keys, contract amounts;
- defects or incidents of a client's system; source code, schemas, identifiers;
- figures taken from a client's repository, such as a share of commits, and claims of rank;
- offers of client material on any terms; recordings.

In doubt, leave it out ([SECURITY.md](SECURITY.md)). Never rewrite the history of this repository, and never delete its branches or tags.
