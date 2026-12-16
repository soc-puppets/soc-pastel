"""Interface packs: contracts and implementations for chip-boundary interfaces.

Each subpackage holds one interface type: its platform-neutral contract,
its implementations (simulation VIP handlers, bench drivers, probes) and any
HDL its simulation implementation needs (in ``hw/``). PASTEL adds that HDL to
every model it builds; ``pastel hdl-files`` lists it for other flows.
"""
