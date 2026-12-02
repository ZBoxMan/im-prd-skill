# Authoring an offline review

The starter contains a working screen, specification and navigation. Preserve their identifiers when revising a file that people have bookmarked.

| Element | Purpose |
| --- | --- |
| `.doc-panel .doc-page#overview` | Static purpose, function list and the main decision path. Use `ol.review-flow` for ordered steps. Links work in a browser and the surrounding text reads without scripts. |
| `.doc-page#rules-<feature>` | One feature. Start with an `h2` that names the user action. Set `data-start` to its opening screen. The specification link is `#rules-<feature>`. |
| `.preview-panel .stage .phone > .screen` | Put each screen directly inside the phone. Give it a unique `data-screen` and its owning `data-feature`. Several paths can enter the same screen. |
| `a[data-state-screen]` | Declare a state once in its feature's specification. Use `href="#state-<feature>/<state>"`, the destination screen as the attribute value and a visible link label. Other links can reuse this address. |
| `tr[data-exception]` | Write the condition, the result the user can observe and a single state link in three cells. Wrap any exact product message in `<span data-feedback>…</span>`. The browser check will look for that wording on the corresponding screen. |
| `a[data-reuse-flow]` | Link to an identified source screen or rule with a stable key and readable name. Internal references must resolve. External citations can be ordinary links. |
| `.conditions[data-anno] label[data-for]` | Place external inputs beside the phone. The label's space-separated screen keys determine where its `select[data-condition]` applies. |
| `meta[name=prd-version]`, `meta[name=changelog]` | Identify the revision and state what changed. |

## Product interactions

A button with `data-to="screen-key"` goes to that screen. For a decision that depends on input or saved data, handle the user's click in the document's business script. Read the current condition with `PRD.condition(key)` and show a destination with `PRD.show(screenKey)` or `PRD.show(screenKey, {state: stateKey})`. Draw the same screen for a deep link and a journey from the preceding step.

Listen on `document` for `prd:show`. Its detail includes `screen`, `feature`, `state` and `source`. A product control emits `action`. Opening a specification link emits `link`. On the first render (`initial`) or on browser traversal (`history`), restore `detail.snapshot` when available. A fresh deep link can prepare its representative state. Call `PRD.remember(value)` with a copy of the current selection, inputs and other demo state when they change. Browser Back, Forward and refresh can then show the reviewer's own choices.

Listen for `prd:reset` to restore the example's fixtures, selection, inputs and messages. Register these listeners after the runtime slot and before the initial document load completes.

Put author-owned product CSS in its own style element and business code in its own script. For a text-only delivery, keep the overview and feature articles and omit the phone, simulated conditions and product-state controls.

## Files and checks

The build replaces `<style data-prd-shell></style>` and `<script data-prd-runtime></script>` with the package's shared assets. Existing built slots can be reused as input. A source file supplied with a built sibling includes a local preview redirect. The builder removes that redirect from the standalone output. The generated `script#prd-index` contains the feature and state addresses, reused sources and counts from the static specification. Edit the visible definition and rebuild to update it.

The checker validates declarations, destinations, static resource references and the index against the readable document. The browser check opens the result with external requests blocked. Complete the product-specific checks from the real controls as well. A working state link alone does not establish that a user can reach the state from the previous screen.

The starter dimensions are an example. Set the phone width and height to the reference design for the platform and business state under review. Keep the product palette and native controls independent of the document theme.
