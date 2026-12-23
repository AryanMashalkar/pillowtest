"""Plain text rendering of a summary."""

HEADER = "SYNTHETIC evaluation (generated audio, not real rooms or phones)"


def format_report(summary: dict, seeds: range) -> str:
    lines = [HEADER, f"seeds: {seeds.start}..{seeds.stop - 1}", ""]
    for key in ("detection", "wrong_pattern", "false_alarm", "false_siren"):
        lines.append(f"{key:14} {_cell(summary[key])}")
    for key in ("by_snr", "by_noise", "by_alarm", "by_room", "false_alarm_by_noise"):
        lines += ["", key]
        lines += [f"  {name!s:18} {_cell(value)}" for name, value in summary[key].items()]
    lines += ["", f"level_error    {summary['level_error']}", "level_error_by_snr"]
    lines += [f"  {snr!s:18} {value}" for snr, value in summary["level_error_by_snr"].items()]
    return "\n".join(lines)


def _cell(value: dict) -> str:
    if value["rate"] is None:
        return "n=0"
    return f"{100 * value['rate']:5.1f}%  (n={value['n']})"
