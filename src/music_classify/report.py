from music_classify.pipeline import DryRunResult


def render_dry_run_report(result: DryRunResult) -> str:
    lines = [
        "Music Classify dry-run report",
        f"New songs: {result.new_song_count}",
        "",
        "Planned playlist additions:",
    ]
    if result.auto_sync_items:
        for item in result.auto_sync_items:
            lines.append(
                f"- {item.song.title} / {', '.join(item.song.artists)} -> "
                f"{item.decision.genre} ({item.decision.score:.2f})"
            )
    else:
        lines.append("- none")

    lines.extend(["", "Needs review:"])
    if result.review_items:
        for item in result.review_items:
            lines.append(
                f"- {item.song.title} / {', '.join(item.song.artists)} -> "
                f"{item.decision.genre} ({item.decision.score:.2f})"
            )
    else:
        lines.append("- none")
    return "\n".join(lines)
