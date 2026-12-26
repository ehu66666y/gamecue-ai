"""GameCue AI: inspect an offline swap by default. Only --apply, --cache-only or --refresh can write."""
from __future__ import annotations

import sys
sys.dont_write_bytecode = True
if sys.version_info < (3, 11):
    raise SystemExit("Python 3.11 or later required / 需要 Python 3.11 或更新版本")

import argparse
import json
from pathlib import Path

HOME = Path(__file__).resolve().parent
sys.path.insert(0, str(HOME / "adaptation"))
import adapt
import swap_plan


ZH = {
    "fit": "拟合", "calibrate": "仅校准", "reuse": "复用", "repackage": "重新导出",
    "inspect_after_quantization": "量化后判断", "probe_shape": "探测向量规格后判断",
    "duplicate_conversion": "相同量化结果", "check_and_export": "检查并导出",
    "prepare_adapt": "适配剧情工作进程", "prepare_reuse": "准备原版剧情工作进程",
    "converted_digest_unknown": "尚无量化后的摘要", "verified_receipt": "缓存校验通过",
    "probe_contract_changed": "检查依赖已变", "uncached_input": "未命中输入或检查缓存",
    "head_hit": "复用分类器", "head_missing": "缺少分类器", "different_model": "与已选模型内容不同",
    "feature_space_miss": "未命中该向量空间的分类器", "no_matching_task": "无匹配任务",
    "label_contract_changed": "类别或标签顺序已变", "training_or_method_changed": "训练样本或算法已变",
    "policy_hit": "复用阈值", "policy_missing": "缺少阈值", "new_head_key": "按新分类器校准",
    "new_language": "新增语言", "guards_changed": "拦截词或停止词已变",
    "calibration_changed": "校准样本已变", "prefix_changed": "前缀已变",
    "threads_changed": "线程数已变", "protocol_changed": "适配器或协议已变",
    "no_active_encoder": "尚无已选编码器", "environment_changed": "环境已变",
    "task_set_changed": "任务集合已变", "binding_changed": "场景绑定已变",
    "reservation_changed": "预留时间已变", "required": "需要本机安装，未启动检查",
    "pinned": "摘要已核验", "unavailable": "不可用", "if_assembly_needed": "组装新目录时检查",
    "observed": "已记录", "declared": "仅元数据声明", "unknown": "未知",
    "reuse_source": "使用原文件", "quantize": "需量化", "reuse_conversion": "复用量化结果",
    "cached_model": "缓存模型",
    "verified_active": "现用交付目录已校验", "check_at_build": "构建时检查交付目录",
    "delivery_missing": "交付目录缺失，可重建", "artifact_missing": "缺少导出的分类头", "missing_shape": "需重新探测向量规格",
    "runtime_changed": "运行库已变", "builder_changed": "组装工具已变",
    "default": "默认", "project": "项目", "explicit": "指定文件", "godot": "Godot", "python": "前缀感知宿主",
    "quantizer": "量化器", "dotnet10": ".NET 10 SDK", "story": "剧情运行库",
    "storyAdapter": "剧情适配器", "cpuEncoder": "CPU 编码器", "godotOverlay": "Godot 交付目录",
}

EN = {
    "delivery_missing": "Missing overlay", "artifact_missing": "Missing exported head", "missing_shape": "Recheck shape",
    "fit": "fit classifiers", "calibrate": "recalibrate", "reuse": "reuse",
    "probe_shape": "check dimensions and pooling first", "inspect_after_quantization": "decide after quantization",
    "converted_digest_unknown": "Selected model digest pending", "reuse_source": "original bytes",
    "feature_space_miss": "no matching classifier in this space", "new_head_key": "calibrate for new classifier",
    "head_hit": "reuse classifier", "policy_hit": "reuse thresholds", "head_missing": "missing classifier",
    "policy_missing": "missing thresholds", "declared": "metadata only", "observed": "recorded by adapter",
    "verified_active": "Active overlay verified", "check_at_build": "Check overlay during assembly",
    "dotnet10": ".NET 10 SDK", "cpuEncoder": "CPU encoder", "godotOverlay": "Godot overlay",
    "storyAdapter": "Story adapter", "story": "Story runtime", "godot": "Godot", "python": "prefix-aware host",
}

RECOVERY = {
    "empty_inbox": ("请将可信模型数据放入 Models。", "Place trusted model data in Models."),
    "unsupported_format": ("请移走脚本、压缩包等非模型文件。", "Remove scripts, archives and other unsupported files."),
    "unsupported_story_architecture": ("此剧情模型需要兼容的可信适配器。", "This story model needs a trusted adapter."),
    "encoder_overlapping-files": ("请分开训练、校准、验证和盲测路径。", "Separate training, calibration, validation and blind paths."),
    "encoder_dimension-mismatch": ("请核对模型与配置中的向量宽度。", "Check the model width against its profile."),
    "encoder_pooling-mismatch": ("请核对模型与配置中的池化方式。", "Check model pooling against its profile."),
    "encoder_missing-tools": ("请使用匹配的本地 CPU 工具包。", "Use the matching local CPU tool bundle."),
}


def display(report, chinese):
    def label(value):
        return ZH.get(value, value) if chinese else EN.get(value, value.replace("_", " "))

    if report["operation"] != "plan" or report["status"] == "blocked":
        adapt.display(report, chinese)
        error = report.get("error")
        if error in RECOVERY:
            print(RECOVERY[error][0 if chinese else 1])
        elif error == "cache_busy":
            print("如果还有进程在构建，请等待。意外退出后请先确认没有写入进程，再用相同参数加 --cache-only 恢复，保留 SQLite 日志。"
                  if chinese else "Wait for other builds. After a crash, confirm no writer remains, then use the "
                  "same inputs with --cache-only to recover. Keep the SQLite journal.")
        elif error == "build_busy":
            print("请等写入结束后重新检查。" if chinese else "Wait for the writer to finish, then inspect again.")
        elif error in ("changed_cache", "changed_active_artifact", "changed_active_head", "encoder_cache-integrity"):
            print("请保留原目录并校验，必要时在新的 --state 中重建。" if chinese else
                  "Preserve and verify this directory. Rebuild in a fresh --state if needed.")
        return
    print("只读计划。未运行模型、训练或切换配置。" if chinese else
          "Read-only plan. No inference, training or activation.")
    if report.get("exampleRecipe"):
        print("使用驿站示例。自己的任务请放在 Project/recipe.json。" if chinese else
              "Station example. Put your own tasks in Project/recipe.json.")
    if report.get("duplicates"):
        print("相同内容已合并" if chinese else "Duplicates collapsed", report["duplicates"])
    if report.get("unusedProfiles"):
        print("未使用的项目配置" if chinese else "Unused project profiles", report["unusedProfiles"])
    for role, items in report["decisions"].items():
        for item in items:
            print(role, item["input"][:12], "  ", label(item["conversion"]["decision"]), "->", label(item["decision"]))
            if item.get("reason"):
                print("  ", label(item["reason"]))
            if "profile" in item:
                print("   配置" if chinese else "   Profile", label(item["profile"]), label(item.get("target", "")))
            if "pendingTasks" in item:
                print("   待确认" if chinese else "   Pending", ", ".join(item["pendingTasks"]))
            if "shape" in item:
                print("   向量规格" if chinese else "   Shape", label(item["shape"]))
            for reason in item.get("changes", []) + item.get("profileChanges", []):
                print("  ", label(reason))
            for name, task in item.get("tasks", {}).items():
                policies = [lang + " " + label(row["reason"]) for lang, row in task["policies"].items()]
                print("  ", name, " | ".join([label(task["head"]["reason"]), *policies]))
            for group, title in (("developmentVectors", "开发向量" if chinese else "Development"),
                                 ("requiredVectors", "本次需要的开发向量" if chinese else "Needed for this build"),
                                 ("validation", "验证向量" if chinese else "Validation")):
                row = item.get(group)
                if row and "hits" in row:
                    print("  ", title, "复用 / 缺少" if chinese else "hits / missing", row["hits"], "/", row["missing"])
            if "validation" in item:
                if item["validation"]["decision"] == "after_seal":
                    print("   封存后才读取验证集。" if chinese else "   Validation deferred until sealing.")
                else:
                    print("   正式构建将重放验证集。" if chinese else "   Build will replay validation.")
    if report.get("retained"):
        print("沿用" if chinese else "Retained", ", ".join(report["retained"]))
    if report.get("retainedRecipeNotChecked"):
        print("未检查沿用编码器的配方或验证集。" if chinese else "Retained encoder recipe and validation unchecked.")
    delivery = report["delivery"]
    print(" ".join(filter(None, (label(delivery["decision"]), label(delivery.get("reason", "")), delivery.get("root")))))
    for name, check in report["prerequisites"].items():
        print(" ".join(filter(None, (label(name), label(check["status"]), check.get("reason")))))


def run(operation, **options):
    if operation == "plan":
        return swap_plan.plan(**options)
    flags = {"apply": {}, "cache-only": {"cache_only": True}, "verify": {"verify_only": True},
             "refresh": {"refresh_only": True}}[operation]
    result = adapt.adapt(**options, **flags)
    return {**result, "operation": operation}


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    for action, description in (
        ("plan", "Inspect dependency hits, no writes or model execution (default)"),
        ("apply", "Build with the official adapter and activate a complete candidate"),
        ("cache-only", "Populate verified caches, leave active.json alone"),
        ("verify", "Check active files, receipts and SDK compatibility"),
        ("refresh", "Recheck retained components without reading Models or fitting")):
        mode.add_argument("--" + action, dest="operation", action="store_const", const=action, help=description)
    parser.set_defaults(operation="plan")
    for arg, folder in (("models", "Models"), ("state", "Builds"), ("tools", "Tools"), ("kit", "DevKit")):
        parser.add_argument("--" + arg, type=Path, default=adapt.HOME / folder)
    for arg in ("recipe", "profiles", "adapter"):
        parser.add_argument("--" + arg, type=Path)
    parser.add_argument("--precision", choices=("auto", "keep", "q8", "q4"), default="auto")
    parser.add_argument("--threads", type=int, choices=range(1, 9), default=2)
    parser.add_argument("--lang", choices=("zh", "en"), default="zh")
    parser.add_argument("--json", action="store_true", help="Print a private machine-readable report to stdout")
    options = vars(parser.parse_args(args))
    machine, lang = options.pop("json"), options.pop("lang")
    report = run(**options)
    if machine:
        print(json.dumps(report, ensure_ascii=True, allow_nan=False, sort_keys=True))
    else:
        display(report, lang == "zh")
    return int(report["status"] == "blocked")


if __name__ == "__main__":
    raise SystemExit(main())
