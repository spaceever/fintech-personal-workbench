from dataclasses import dataclass


@dataclass
class ReportSection:
    heading: str
    paragraphs: list[str]


@dataclass
class ReportOutline:
    title: str
    sections: list[ReportSection]
    has_missing_data: bool


def _summary_paragraph(facts):
    online = facts.by_status.get("已上线", 0)
    active = facts.by_status.get("进行中", 0) + facts.by_status.get("开发中", 0)
    pending = facts.by_status.get("待跟进", 0)
    return (
        f"报告期内共纳入项目{len(facts.projects)}项，其中已上线{online}项，"
        f"进行中及开发中{active}项，待跟进{pending}项。"
    )


def _supplement(supplements, key):
    return (supplements or {}).get(key, "").strip()


def _progress_items(facts, supplements):
    items = []
    progress_notes = _supplement(supplements, "progress_notes")
    if progress_notes:
        items.append(progress_notes)
    for update in facts.progress_updates[:5]:
        items.append(f"{update.project.scenario}：{update.summary}")
    for milestone in facts.completed_milestones[:3]:
        items.append(f"{milestone.project.scenario}完成{milestone.name}。")
    if not items:
        items = [
            "本期重点工作以需求推进、方案沟通和存量事项跟踪为主，相关事项仍需持续补充过程记录。"
        ]
    return items


def _reflection_items(facts, supplements):
    items = []
    stale_count = len(facts.stale_projects)
    pending_count = facts.by_status.get("待跟进", 0)
    if stale_count or pending_count or facts.missing_metrics:
        items.append(
            "从推进情况看，部分事项仍存在进展更新不及时、前置条件不清或交付口径不完整等情况，"
            "反映出需求澄清、责任协同和过程留痕还需进一步前置和压实。"
        )
    else:
        items.append(
            "从推进情况看，整体工作保持连续推进，但仍需在成果沉淀、复盘评估和跨部门协同效率方面持续提升。"
        )
    if facts.closed_risks:
        items.append(
            f"本期已关闭风险问题{len(facts.closed_risks)}项，后续仍需关注同类问题是否反复出现。"
        )
    reflection_notes = _supplement(supplements, "reflection_notes")
    if reflection_notes:
        items.append(reflection_notes)
    return items


def _next_plan_items(facts, supplements):
    items = []
    next_plan_notes = _supplement(supplements, "next_plan_notes")
    if next_plan_notes:
        items.append(next_plan_notes)
    for item in facts.projects:
        if item.status not in {"已上线", "已取消"}:
            items.append(
                f"持续推进{item.scenario}，围绕“{item.objective_deliverables or '目标和交付物'}”明确后续动作和完成时限。"
            )
    if not items:
        items.append("持续跟踪已上线事项运行成效，做好问题反馈、效果评估和经验复用。")
    return items[:6]


def _coordination_items(facts):
    items = []
    for item in facts.stale_projects[:3]:
        department = getattr(item, "department", "") or "相关部门"
        items.append(f"需协调{department}及时更新{item.scenario}进展和下一步计划。")
    for item in facts.missing_metrics[:3]:
        items.append(f"需补充{item.scenario}的目标及交付物，明确验收口径。")
    if not items:
        items.append("暂无需专项升级协调事项，后续按项目计划持续跟踪。")
    return items


def generate_outline(template_key, facts, supplements=None):
    if template_key != "half_year":
        raise ValueError("不支持的报告模板。")
    year = facts.date_to.year
    has_missing = bool(facts.missing_metrics) or not facts.projects
    if facts.missing_metrics:
        has_missing = True
    return ReportOutline(
        title=f"{year}年上半年工作总结及下半年重点工作安排",
        sections=[
            ReportSection("一、总体情况", [_summary_paragraph(facts)]),
            ReportSection("二、重点进展", _progress_items(facts, supplements)),
            ReportSection("三、问题反思", _reflection_items(facts, supplements)),
            ReportSection("四、下步安排", _next_plan_items(facts, supplements)),
            ReportSection("五、需协调事项", _coordination_items(facts)),
        ],
        has_missing_data=has_missing,
    )
