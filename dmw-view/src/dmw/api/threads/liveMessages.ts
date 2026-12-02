// Stand-in for DMW frontend/src/api/threads/liveMessages.ts: the two set types the view reads, as the generated live schema gives them.

/** One anchored annotation: half-open code-point offsets into the document text. */
export interface Annotation {
  readonly end: number;
  readonly label: string;
  readonly note: string;
  readonly quote: string;
  readonly segment: string;
  readonly start: number;
}

export interface AnnotationSet {
  readonly annotations: readonly Annotation[];
  readonly document: string;
  readonly documents?: readonly string[];
  readonly label_list: string;
  readonly output_kind: "annotation_set";
}

export interface InstanceDataSet {
  readonly document: string;
  readonly documents?: readonly string[];
  readonly model: string;
  readonly output_kind: "instance_data_set";
  readonly statements: readonly {
    readonly evidence: readonly { readonly segment: string; readonly start: number; readonly end: number; readonly quote: string }[];
    readonly note: string;
    readonly triples: readonly string[];
  }[];
}
