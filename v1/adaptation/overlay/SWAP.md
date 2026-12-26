# Plan an offline model swap

[简体中文](SWAP.zh-CN.md) · [Build and deploy](ADAPT.md) · [Encoder recipe](autofit/ENCODER.md) · [Story workers](autostory/README.md)

Place trusted **model data only** in `Developer/Models`. Run `swap.cmd` on Windows or use Python 3.11+ from `Developer`. The default action only reads data. It creates no cache, launches no model or external tool, fits no classifier and leaves `Builds/active.json` untouched. Existing `adapt.cmd` and `adapt.py` still perform the original automatic build.

```powershell
python -I -X utf8 -B -S swap.py --lang en
python -I -X utf8 -B -S swap.py --apply --lang en
python -I -X utf8 -B -S swap.py --verify --lang en
```

Use the same options for the plan and build. For example, inspect a different project in isolation with the bundled two-choice gate recipe. Keep the original precision for this experiment.

```powershell
$project = @('--state', 'GateBuild', '--recipe', 'autofit/gate/recipe.json', '--precision', 'keep')
$plan = python -I -X utf8 -B -S swap.py @project --json | ConvertFrom-Json
$plan.decisions.encoder | Select-Object input, decision, wouldTrain, wouldCalibrate, developmentVectors
python -I -X utf8 -B -S swap.py @project --cache-only --lang en
python -I -X utf8 -B -S swap.py @project --apply --lang en
python -I -X utf8 -B -S swap.py --state GateBuild --verify --lang en
```

| Mode | Scope |
| --- | --- |
| No mode or `--plan` | Inspect the inbox, role dependencies and fit cache. `--json` writes the private report to standard output. |
| `--cache-only` | Allow conversion, fitting, checking and caching. Keep the active pointer. |
| `--apply` | Run the standard builder against the current inputs. Activate a complete overlay only after its checks. |
| `--verify` | Check the installed candidate, its receipts and SDK compatibility. Ignore the inbox. |
| `--refresh` | Recheck stale retained components and update the overlay if necessary. Ignore the inbox and skip fitting. |

A plan describes the inputs at inspection time. The builder checks them again. Exit code 0 on a plan means inspection completed. Check `prerequisites` for unavailable tools and pending native probes. Exit code 1 indicates blocked input, damaged data or an unavailable check. Never publish a partial report from a blocked run as an approval.

## Read the decisions

- Files are identified by SHA-256. A rename keeps the same input. Duplicate bytes count once. Each different encoder gets its own decision even at the same width. Submit **all encoders to keep** together. A swap containing only another role may retain the current encoder and reports `retainedRecipeNotChecked`. Its recipe was skipped.
- The default recipe is `Project/recipe.json` or the station example if absent. `Project/profiles.json` maps original model digests to options such as a required prefix. `--profiles` selects a strict per-run file. `--models`, `--state`, `--tools`, `--kit`, `--threads` and `--precision` have the same meaning as in the [build guide](ADAPT.md). Keep these folders separate. Never place tools, configuration or scripts in Models.
- `shape=declared` means the plan used metadata. Only a successful adapter run can confirm the actual shape. A missing pooling mode may require `probe_shape`. For a pending floating-point conversion, `inspect_after_quantization` leaves `trainingRequired` null until the selected bytes are known. Repeat the plan after `--cache-only` for the verified conversion and measured shape.
- `developmentVectors` counts distinct training and calibration strings. Each task has a head key and language-specific policy keys. `wouldTrain` lists the small classifiers to fit. `wouldCalibrate` maps tasks to affected languages. A model, prefix, adapter or thread change can invalidate the vector space. Label order and training data affect the classifier. Calibration examples, block and halt phrases affect the corresponding language policy.
- `repackage` means the required classifier and policy records exist but the sealed profile or its export needs work. A binding, time reservation or compatible wire change can take this route. `projectedSeal` predicts the exact artifact bytes from verified hits. `delivery.decision=verified_active` requires matching ordered roles and an intact active overlay. Other combinations are checked during assembly.
- Validation is deferred until all heads and policies are sealed. On a full hit the plan checks validation paths, fingerprint and vector availability. The build replays validation and reports wrong active suggestions. Validation changes alone never train or calibrate. Blind `test` files remain unopened.

## Compatibility and recovery

The loader checks content and declared capabilities across vendors. The local encoder adapter must support the actual GGUF architecture, pooling and tensor layout. Its width limit is 2,048. Successful metadata inspection cannot guarantee native compatibility. Story generation uses the separately checked Qwen2 profile and its pinned worker. GC09 and GCG1 use role-specific checks with the .NET 10 SDK. Other formats need a trusted adapter. No downloader, inbox plugin or script execution path is added.

Keep your state directory private. The planner refuses live SQLite journals and incompatible cache entries. If `build_busy` or `cache_busy` appears, let the writer finish and inspect again. If integrity checks fail, preserve the old directory, verify it, then build in a fresh `--state` from known-good inputs. A failed build can leave verified cache records but keeps the previous pointer. Reverting a successful swap requires selecting the earlier state or resubmitting the previous model set and recipe. Test the resulting overlay in a copy of your project before deployment.

Run `python -I -X utf8 -B -S checks/check_swap_plan.py` for the offline synthetic regression suite. It never loads a real model.
