# src/dmw: DMW's regest view, copied

Everything in this folder keeps the path it has in DMW's `frontend/src/`, so a file here and its
original can be compared with `diff`.

- **Copied byte for byte** from HisQu/datamodel-workflow, branch `v2`, commit `261b20e2`: every file
  listed in [`../../scripts/dmw-files.txt`](../../scripts/dmw-files.txt) (68 files: the regest view,
  the statement cards, the annotation marks, their helpers and DMW's theme CSS). Nothing in them is
  edited. `node scripts/sync-from-dmw.mjs <DMW>/frontend/src --check` says whether they still match
  a DMW checkout, and without `--check` copies them again, with the texts they use
  (`../texts/en.json`, `../texts/de.json`).
- **Stand-ins**, each starting with `// Stand-in for DMW frontend/src/...`: the parts of DMW that
  the package has no use for or no server for. They keep DMW's names and types, so the copied
  files compile unchanged.

| Stand-in | In DMW | Here |
|---|---|---|
| `api/content/itemsApi.ts` | reads the view profile a project binds to the role `abox_view` | reads the profile given to `RegestView` |
| `api/content/ontologyApi.ts` | lists a model version's terms from the server | the term listing given to `RegestView` |
| `api/**` others | API decoders | the types only |
| `errors/uiError.ts` | the app's error model | the one refusal the view reads ("no profile bound") |
| `features/chatReferences/index.tsx` | asking DMW's agent about a selection | no agent; the correction request goes to `onCorrectionRequest` |
| `features/knowledgeData/index.ts`, `features/ontology/index.ts` | the folders' public exports | the same lines, without the app's pages |
| `features/ontology/viewer/ontologyModel.ts` | the Data model's tree | `orderedLabels` only, as it is there |
| `shared/routing/appPaths.ts`, `shell/workspace/*` | links into DMW's workspace | a route handed to `onOpen` |
| `ui/buttons/LockedButton.tsx`, `ui/feedback/requirement.ts`, `api/access/decisions.ts` | permission-gated controls | every control shown; permissions are the host's |
| `projects/projectContext.ts`, `shared/loading/useLoad.ts` | the project menu, load state | none / the type |
