enum ImplicitKind {
  SEAPORT
  CANNOT_TELL
}

class ScoredKeyCandidate {
  name string @description("proposed name for the denormalized split-key dimension, e.g. 'port'")
  anchor_iri string @description("a suggested upper-ontology (gist) class IRI for the dimension")
  score float @description("0.0-1.0 calibrated confidence")
  rationale string @description("one sentence on why")
  kind ImplicitKind? @description("ProposeImplicitKind only: what kind of thing the labels are; null elsewhere")
}

function ProposeSplitKeyName(markers: string[], context: string) -> ScoredKeyCandidate[] {
  client Claude
  prompt #"
    A document's rows are grouped under repeating section markers (bare values, no field
    name attached): {{ markers }}.
    Document context: {{ context }}
    What single dimension do these markers name (e.g. "port", "region", "commodity")?
    Propose one or more ranked candidate names, each with a suggested upper-ontology
    (gist) anchor class and a calibrated confidence.
    {{ ctx.output_format }}
  "#
}

function ProposeImplicitKind(labels: string[], headers: string[]) -> ScoredKeyCandidate {
  client Claude
  prompt #"
    A document table has a column of bare labels (no field name attached): {{ labels }}.
    The column headers of the table are: {{ headers }}.
    What kind of thing are these labels? Answer only in the `kind` field. Use SEAPORT if they
    are names of seaports. Use CANNOT_TELL if you are not sure; never guess. Set `score` to your
    calibrated confidence and give one sentence of `rationale`. `name` and `anchor_iri` are
    ignored: leave them empty.
    {{ ctx.output_format }}
  "#
}
