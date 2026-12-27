# quantifize-models

A small model that reads the titles of calendar feeds for quantifize: whether an entry opens something or is a deadline, and
which part of a course's title is its name, kind, group or number. It runs on the device; nothing is sent anywhere.

So far it knows titles from universities best; the next round is to widen that (clubs, school, work, health, culture).

It is trained on made-up titles only (`data/`), never on anybody's feeds. German and English.

- `data/`: how the training titles are made and checked. `train.py`, `evaluate.py`, `reader.py`: training, testing, reading.
- `tests/`: the titles it is tested with, made up too.
- `release.py`: puts a signed release together and tags it; pushing the tag publishes it (`.github/workflows/release.yml`,
  after `verify.py`). The app takes only what's signed with our key, `signing-key.pub`.

It is based on [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) (MIT license), cut down to the
pieces German and English need.
