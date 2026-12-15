# Blueprint

The shared contract of the ESDM generator family: types, functions, error codes, constants and stored shapes that
every generator implements the same way.

| File                          | What it holds                                                                                                                                                                    |
|-------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [BLUEPRINT.md](BLUEPRINT.md)  | the contract and its change rules                                                                                                                                                |
| [tests.md](tests.md)          | the tests every generator has, with their IDs, tiers and proposals; [tests.json](tests.json) is the machine form                                                                 |
| [vectors/](vectors/README.md) | inputs and expected results of the pure functions, the model checks and the search, run by all seven generators; the vectors of 0.5 and 0.6 in `vectors/0.5/` and `vectors/0.6/` |
| [CHANGELOG.md](CHANGELOG.md)  | what each version added                                                                                                                                                          |

Current version: **0.6.0**, released on 2026-12-15 (see rule 8). Generators implementing it carry version `0.6.z`.
Only esdm-2-nimbus builds it; the other six generators stay at 0.3.1 (change rule 2) and read this repository at the tag
`v0.3.1`. Its examples are in [examples/](../examples/README.md), its scenarios in
[conformance/scenarios/](../conformance/README.md).
