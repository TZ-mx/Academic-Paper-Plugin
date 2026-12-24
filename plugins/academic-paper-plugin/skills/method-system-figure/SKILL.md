---
name: method-system-figure
description: Draw, revise, or audit academic Method system overviews, training diagrams, and network architecture figures from implementation code or verified workflow notes, then map their stages and modules to the Method headings. Use for 第三章或第 III 章方法图、系统概述图、方法框架图、网络结构图和图文对应.
---

# Method System Figures

Draw the system overview before drafting Method prose when a new Method section or architecture is requested. For a revision, compare the existing figure and headings with the implementation. Use the paper's venue and chapter numbering. In the rest of this skill, Section III means the Method section.

## Coordinate with the writer

Use the [shared Method workflow](../song-paper/references/section-framework.md#method) for the heading and connection map. Read the supplied evidence and established terminology first. If the model version, target source or signal route cannot be resolved, ask for the missing evidence and keep the affected edge provisional. Never infer training stages from a sample diagram. A direct diagram request can end at the preview. For a writing request, hand the reviewed mapping to `song-paper` once, without starting a second drawing cycle.

## Establish the data flow

1. Read the active experiment entry point, configuration, data preparation, model forward pass, training objective, and inference code where they exist. When only author-approved workflow notes are available, use those notes and mark unresolved operations or dimensions. Use the existing manuscript to preserve established terminology. Resolve any difference between a claimed configuration and the code before drawing it as fact.
2. Identify what enters the system, what it returns, and what must be fitted or constructed during training. For each stage, record its purpose, producer, input, operations, output, and consumer. For each cross-stage connection, record the exact name or symbol, its meaning, and whether it carries data, supervision, or learned parameters.
3. Group related operations into modules with short names. Give each functional stage a titled panel and each module a numbered short heading within that panel. Show meaningful internal steps as short labels joined by arrows. Use separate inputs for independent streams and join them at the actual alignment or fusion operator. Put parameter lists, full formulas, and routine implementation details in the text. Keep any dimension or parameter that the reader needs to distinguish two interfaces.

## Choose one or two figures

- Begin with one system overview. Test it at the final column or page width. Keep one figure if all modules, their internal flow, and the cross-stage connections are readable.
- Add a second figure when a dense stage, such as network training, needs a separate view to make its serial blocks, branches, weight transfer, or objectives readable. Expand that stage alone and use its exact inputs, outputs, and symbols from the overview. The overview must still show where the stage fits in the system.
- Use the evidence to decide how many stages or modules are needed. Panels in an overview describe functional stages. Labels such as Stage 1 and Stage 2 inside a training panel describe training stages.

## Draw and check the figure

- Keep each panel header to its number and title. Place essential dimensions next to their own operations. Move repeated explanations and implementation details into the caption or Method. Expand every abbreviation on the same figure, preferably at its first use or beside the repeated block, for example Residual block (R).
- Place producers and consumers on a common axis and draw a straight arrow first. Reposition blocks before adding bends. Connect dependent panels visibly. Label cross-panel data and mark actual branches with junction dots. For an input from another figure, name the source panel and reuse its symbol.
- Trace each loss back to both its prediction or feature and its supervision target. Draw their arrows into the same loss group. Preserve direct encoder-to-loss paths and distinguish a supervised intermediate from the rendered output. Keep the objective outside the inference path. Reject floating loss lists, isolated dependent modules, and symbols introduced only at a loss.
- For an explicitly requested static review, export the rendered preview in the requested format and defer editable reconstruction until requested.
- For formal production use the visual grammar in [the layout guide](references/layout-and-example.md). Prefer editable TikZ for an established LaTeX/TikZ project or a new LaTeX-first diagram. Use the existing editable source when revising and honor the author's tool preference. For Visio, use the separately installed Illustrator workflow and save VSDX. For either backend, deliver the editable source and the PDF or other venue-compatible export used in the manuscript. A Mermaid or AI sketch can be a composition reference.
- Use solid charcoal arrows for forward flow, thin orthogonal routing, and explicit junctions for fan-out. Use a muted solid red arrow for checkpoint or weight transfer and red dashed arrows for target/prediction links to a loss when those links are shown. Use dashed neutral outlines for frozen modules. Define only the markings that appear in the figure. Use short labels on cross-panel arrows so the reader can trace where each tensor or symbol originates and what consumes it.
- Distinguish the preparation of fixed targets, the model forward path, and the optimization objective. Keep training-only targets out of the inference input path. Where a frozen decoder carries a differentiable path, show frozen weights and describe the gradient route in the text. A checkpoint arrow denotes parameter reuse. A predicted latent arrow denotes a tensor.
- Render the figure and inspect it at manuscript size. Follow each connection from source to destination and check the actual serial, parallel, and repeated operations against the code. Check title alignment, type size, text-to-edge clearance, connector crossings, and panel spacing. Adjust the layout or split a dense stage before reducing the type size.

## Write Method from the reviewed figure

When prose is requested, `song-paper` writes from the reviewed mapping. Open the section with the problem, main input and output, and the overview reference. Use the overview panel titles for subsections in the same order, and the module titles for the numbered subheadings. For each module, explain its purpose and incoming data, then its implementation, equations or training details, and outgoing data. Reuse the exact labels and symbols in the detailed figure and the captions. Define symbols, tensor axes, and units where first needed. Review the figure and text together before delivery.
