"""The presses of the chat bar and the guidance panel as specs and story tests make them, each sent to the resource it
changes: a stage, a practice, a format chip, a collection of rules, one rule, Rules, Cross-file, or the files shown."""


def choose(session, stages: list[str] | None, practices: list[str] | None, formats: list[str] | None = None) -> None:
    """Choose exactly these stages and practices for session, a list left out unchanged, in one write of its
    session.json raising its guidance version once, as a session another CDD saved can hold them; then exactly the
    format chips formats, when given (*Formats.choose*)."""
    def chosen(fields) -> None:
        if practices is not None:
            for practice in session.practices.every:
                fields.practice(practice.name).enabled = practice.name in practices
        if stages is not None:
            fields.guidance.stages = list(stages)

    if stages is not None or practices is not None:
        session.record.update(chosen, f"stages {stages}, practices {practices} chosen")
        session.guidance_version.changed()
    if formats is not None:
        session.formats.choose(formats)


def press(session, part: str, name: str = ""):
    """A press of the stage, practice, format chip, collection of rules (rules), rule, Rules (rules_counted), Cross-file
    (cross_file) or files shown (files) called name, as a page sends it to the resource it changes, turning it the other
    way. Answers the read every page follows."""
    rules = session.rules
    if part == "stage":
        stage = session.stages[name]
        stage.enable(not stage.enabled)
    elif part == "practice":
        practice = session.practices.named(name)
        practice.enable(not practice.enabled)
    elif part == "format":
        session.formats.enable(name, name not in session.formats.enabled)
    elif part == "master":
        session.formats.make_master(name)
    elif part == "files":
        session.files_filter.show(name)
    elif part == "rules":
        rules.turn_rules_on(name, not rules.collection_on(name))
    elif part == "rule":
        rules.turn_rule_on(name, rules.rule_off(name))
    elif part == "cross_file":
        rules.turn_cross_file_on(not rules.is_cross_file)
    elif part == "rules_counted":
        rules.count(not rules.are_counted)
    else:
        raise ValueError(f"no press of {part!r}")
    return session.guidance


def press_through(answer, session: str, part: str, name: str) -> dict:
    """A press of the stage, practice or format chip called name, as a page sends it through the cdd server's tools:
    the read every page follows (session.guidance_selection) says how the chip is drawn, and the press asks the
    resource it changes for the other way (session-stage.enable, practice.enable, formats.enable), or makes the chip
    the master (formats.make_master), or shows the files called name (files-filter.show). answer(tool, args) answers a
    tool's call. Answers the read again."""
    drawn = answer("session.guidance_selection", {"session": session})
    if part == "stage":
        enabled = next(stage["enabled"] for stage in drawn["stages"] if stage["name"] == name)
        answer("session-stage.enable", {"session": session, "stage": name, "is_enabled": not enabled})
    elif part == "practice":
        enabled = next(practice["enabled"] for practice in drawn["practices"] if practice["name"] == name)
        answer("practice.enable", {"session": session, "practice": name, "is_enabled": not enabled})
    elif part == "format":
        answer("formats.enable", {"session": session, "name": name, "is_enabled": name not in drawn["formats"]["enabled"]})
    elif part == "master":
        answer("formats.make_master", {"session": session, "name": name})
    elif part == "files":
        answer("files-filter.show", {"session": session, "value": name})
    else:
        raise ValueError(f"no press of {part!r}")
    return answer("session.guidance_selection", {"session": session})
