#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 wiki 物品分类清单（Obsidian 笔记）生成 work/data/categories.json。

清单里每个物品链接的图片文件名是 Item_<id>.png，<id> 就是游戏内部物品 id；
所以不需要再做名字匹配。脚本会校验：
  * 每个 id 都在 work/data/items.json 里；
  * 全部物品都被恰好一个分类收录（不重不漏）。

用法: python work/tools/extract_categories.py [清单.md 路径]
默认路径: C:/Users/Administrator/Documents/Obsidian Vault/未知伤亡/未知伤亡物品分类清单.md
"""
import io
import json
import os
import re
import sys

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ITEMS = os.path.join(WORK, "data", "items.json")
OUT = os.path.join(WORK, "data", "categories.json")
DEFAULT_NOTE = r"C:\Users\Administrator\Documents\Obsidian Vault\未知伤亡\未知伤亡物品分类清单.md"

# wiki 分类名 -> 代码里用的 slug（保持固定顺序）
SLUGS = {
    "医疗类": "medical",
    "药品类": "drug",
    "食物类": "food",
    "液体类": "liquid",
    "容器类": "container",
    "工具类": "tool",
    "实用物品类": "utility",
    "废料类": "trash",
    "其他": "other",
    "不可获取": "unobtainable",
}

HEAD_RE = re.compile(r"^!\[[^\]]*\]\([^)]*\)\s*(.+?)\s*$")
NAME_RE = re.compile(r"\[([^\[\]]+)\]\(https://casualtiesunknown\.huijiwiki\.com/wiki/[^)]*\)")
IMG_RE = re.compile(r"Item_([A-Za-z0-9_\-]+)\.png")


def parse_note(path):
    cats = []
    cur = None
    for raw in io.open(path, encoding="utf-8"):
        line = raw.strip()
        if not line:
            continue
        m = HEAD_RE.match(line)
        if m:
            cur = {"name": m.group(1), "items": []}
            cats.append(cur)
            continue
        if line.startswith("- ") and cur is not None:
            names = NAME_RE.findall(line)
            imgs = IMG_RE.findall(line)
            if not names or not imgs:
                raise ValueError("无法解析条目: " + line[:80])
            cur["items"].append({"id": imgs[0], "name": names[-1]})
    return cats


def main():
    note = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_NOTE
    if not os.path.exists(note):
        raise SystemExit("找不到分类清单: " + note)
    items = json.load(io.open(ITEMS, encoding="utf-8"))["items"]
    known = {it["id"]: it for it in items}

    raw_cats = parse_note(note)
    out_cats = []
    seen = {}
    problems = []
    for c in raw_cats:
        slug = SLUGS.get(c["name"])
        if slug is None:
            problems.append("未知分类名: " + c["name"])
            slug = c["name"]
        ids = []
        for it in c["items"]:
            iid = it["id"]
            if iid not in known:
                problems.append("id 不在 items.json: %s (%s / %s)" % (iid, c["name"], it["name"]))
                continue
            if iid in seen:
                problems.append("重复收录: %s (%s 与 %s)" % (iid, seen[iid], c["name"]))
                continue
            seen[iid] = c["name"]
            ids.append(iid)
        out_cats.append({"id": slug, "name": c["name"], "items": ids})
    missing = [i for i in known if i not in seen]
    if missing:
        problems.append("未被任何分类收录: " + ", ".join(missing))

    result = {
        "generatedBy": "work/tools/extract_categories.py",
        "source": os.path.basename(note),
        "count": sum(len(c["items"]) for c in out_cats),
        "itemCount": len(items),
        "categories": out_cats,
        "problems": problems,
    }
    json.dump(result, io.open(OUT, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    print("分类: %d 类 / %d 件（物品表 %d 件）" % (len(out_cats), result["count"], len(items)))
    for c in out_cats:
        print("  %-12s %-8s %d" % (c["id"], c["name"], len(c["items"])))
    if problems:
        print("问题:")
        for p in problems:
            print("  -", p)
        sys.exit(1)
    print("校验: 全部物品恰好被一个分类收录")


if __name__ == "__main__":
    main()
