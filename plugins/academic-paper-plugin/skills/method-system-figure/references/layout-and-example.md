# Method diagram layout

Use these defaults when the paper has no established design. Fit the figure to the journal's actual text width. Use a white canvas with pale stage fills, thin gray outlines, and dark labels.

| Role | Starting color |
| --- | --- |
| Ink | #252A2D |
| Forward connectors | #545A5E |
| Rules and fine borders | #A7ADB0 |
| Panel header and neutral joins | #F2F3F2 |
| Signal path or trainable processing | #DDEAF0 |
| Derived features | #E5EBDD |
| Visual targets or auxiliary branch | #F2E7D7 |
| Weight transfer and loss connections | #974840 |

Apply a color to a consistent category across related figures. In image-heavy panels, keep the background white and apply fills only to functional blocks. Use the paper's labels and math font. For a roughly 180 mm figure, start with approximately 9–10 pt panel headings, 8 pt node labels, and 7–8 pt annotations. Review the result after the manuscript scales it. Align title bars, borders, node centers, and ports. Leave small, regular gaps for arrowheads and labels. Use a wider module for a longer operation chain. Crop to the actual artwork.

## System overview and detail

For a system that predicts visual outputs from sensor inputs, three panels might provide the Method headings. The stage and module counts come from the actual system.

- **Data Acquisition** contains Signal Recording and Video Recording. Sensor samples and video frames enter separate paths.
- **Data Processing** contains Stream Alignment, Visual Targets, and Feature Preparation. Stream Alignment might contain parse → match → resample. Mark the two streams at the alignment inputs. Route accepted sample IDs to target selection and aligned sensor windows to feature preparation. Put related operations in the same colored module and keep the paths between modules labeled.
- **Two-Stage Prediction** contains Visual Model Training and Sensor-Conditioned Prediction. Paired frames train the visual model. Derived sensor features enter the prediction path. Visual targets enter the supervised objective. A separately marked connection carries the trained weights.

In this example the detail figure expands the training panel. For a jointly trained model show the shared encoder, actual parallel outputs and losses without inventing a checkpoint transfer. Keep repeating convolution or upsampling operations in compact, sequential blocks. Place output shapes beside the corresponding stages. Draw each serial residual stack on the main path and give any parallel head its own arrow. Show which modules from the first stage are reused. Link cached targets and predictions to their corresponding objectives. Keep exact loss coefficients and per-layer hyperparameters in the text when the figure is readable without them.

## Connection and notation review

1. Start at each output and follow the arrows back to the inputs. Check that each intermediate has a producer, including values used only in training. When an overview is expanded, identify the source of external features and targets by panel and use the same names in both figures.
2. Place the training objective beside its producing branches. Align one loss group per row, with predictions entering from one side and corresponding targets from the other. Draw the direct routes used by the code. A feature loss may tap the encoder, while a reconstruction loss may tap a patch before rendering. A grouped loss may use the same target as another loss.
3. Keep joins, splits, and unrelated crossings visually distinct. Use a dot at an actual branch and a gap at an unavoidable crossing. Prefer straight segments and the fewest bends. Keep lines clear of headings, labels, and unrelated boxes.
4. Hide the caption and check that every shortened block name can be decoded on the figure itself. Expand the first occurrence or place a compact definition next to the repeated blocks. Keep title bars free of explanations, parameter lists, and legend sentences. Retain the details in the text when they affect reproducibility.

## TikZ delivery

Adapt [the shared diagram styles](../assets/method-diagram-style.tex) in the paper's figure directory. Keep local images as separately referenced assets. Compile each standalone figure, include its PDF in the manuscript, and inspect the compiled page. Keep the source, used style files, and included assets with the figure. Record the source and export paths and hashes through the plugin's artifact manifest when using the full workflow.
