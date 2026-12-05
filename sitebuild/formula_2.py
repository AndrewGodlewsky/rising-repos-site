"""Formula 2's words for a row, kept while site-data/ holds board days that formula 2 ranked (#428).

AndrewGodlewsky/RisingRepos#339 replaced formula 2 with formula 3, and RisingRepos then publishes every board day
again, ranked by formula 3, in one commit. Until that commit lands, a board day's file names formula 2, and its rows
are worded here exactly as the site worded them before formula 3. `formatting.formula_of` tells a board's formula from
its file, and `formatting.why`, `formatting.growth`, and `history.drawing_words` hand a formula 2 row to this module.

Once no file in site-data/ names formula 2, this module goes, with every other part that words formula 2 alone: those
three hand-offs, the formula 2 branches of `formatting.own_pace` and `charts.pace_chart`, of board.html and
baseline.html, and of the opened row's drawing in templates/js/opened-row.js.
"""

from sitebuild.formatting import figure, rounded, signed, times


def why(row: dict) -> dict:
    """Why a formula 2 row's repository is on its board, in words, from the numbers its file gives the row as its
    score worked them out (AndrewGodlewsky/RisingRepos#49): `line` for the row, and `detail`, the score and the sum it
    came from, for the row's expanded view, with `gained`, the line's first half, and `above`, the stars above its own
    trend or None, which the opened row's drawing labels itself with. The site works out no score: it rounds what it
    shows, and tells from the numbers which of these the row is.

    - Its usual pace, its baseline, was no lower than the divisor its recent pace took: the line gives the stars it
      gained above that pace and its score as a multiple of it, and the detail names that multiple as the score and
      gives its sum without writing the score a second time. Each figure costs the root's transfer budget about 2.5
      bytes a row gzipped, and a row that wrote it twice took the site eval's 713-row test over 100,000 bytes.
    - Its usual pace was under that, the floor, and at least nothing: a multiple of the floor is no multiple of the
      repository's own pace, so the line says the pace was under the floor and gives no multiple.
    - It had been losing stars: the line gives the stars it gained, since its gain above a falling pace is not what
      the excess counts.
    - The loss rule left a recent day out: the line gives the stars of the days kept, since the excess is measured
      as if over every recent day, and the detail says that a day was left out.
    """
    score, stars, days, baseline, divisor = (
        row[name] for name in ("score", "recent_stars", "recent_days", "baseline", "divided_by")
    )
    span = "1 day" if days == 1 else f"{days} days"
    floor = f"{figure(divisor, 2)} star{'' if divisor == 1 else 's'} a day"
    written = figure(stars, 0)
    total = f"Score {figure(score, 2)} = {written} stars ÷ {span} ÷ {figure(divisor, 2)}"
    if baseline >= divisor:
        pace = f"{times(score)}× its usual pace"
        detail = f"That multiple is its score: {written} stars ÷ {span} ÷ its usual {figure(baseline, 2)} a day"
    elif baseline >= 0:
        pace = f"its usual pace was under {floor}"
        detail = f"{total}: its usual {figure(baseline, 2)} a day counts as {floor}"
    else:
        pace = "it had been losing stars"
        detail = f"{total}: it lost {figure(-baseline, 2)} a day before, which counts as {floor}"
    left_out = row["days_left_out"]
    # The excess is the stars above its own trend only when it covers every recent day and the pace was not falling.
    above = None if left_out or baseline < 0 else figure(row["excess"], 0)
    gained_text = f"{signed(written)} in {span}" if above is None else f"{signed(above)} above its own trend"
    if left_out == 1:
        detail += ". A recent day that lost too many stars to be believed is left out"
    elif left_out:
        detail += f". {left_out} recent days that lost too many stars to be believed are left out"
    return {"line": f"{gained_text} · {pace}", "detail": detail + ".", "gained": gained_text, "above": above}


def growth(row: dict) -> dict:
    """A formula 2 row's growth, as the Baseline page's table and an opened row give it: the multiple the ranking
    itself uses, its recent pace over its baseline, in the file's own numbers, or, where the file gives no honest
    multiple, what it does give. `multiple` is the score written as a multiple ('130×') when the repository's baseline
    was at least the floor it was divided by; otherwise None, and `pace` is its score, its recent stars a day, since a
    baseline under the floor counts as the floor of 1, with `note` saying why. The site computes nothing: it rounds the
    score the file gives, as `times` and `figure` do."""
    score, baseline, divisor = row["score"], row["baseline"], row["divided_by"]
    if baseline >= divisor:
        return {"multiple": f"{times(score)}×", "pace": None, "note": None}
    return {
        "multiple": None,
        "pace": f"{figure(score, 1)} a day",
        "note": "baseline under 1 a day" if baseline >= 0 else "it had been losing stars",
    }


def drawing_words(row: dict) -> tuple[list, list[str]]:
    """What a formula 2 row's opened drawing of its own pace against what it gained is drawn from and labelled with:
    the numbers its lines take, [its baseline a day, to two places, its recent stars, its recent days], and its words,
    [the label at the end of what it gained, the label at the end of its own pace, the label of its usual pace, and the
    whole of it in a sentence for a screen reader]. Its first label is the first half of the row's line, from `why`: a
    row whose recent pace kept one day, or that had been losing stars, is not above its own trend, so it gives what it
    gained. Every figure takes its sign as `figure` and `signed` give it.

    A row whose recent pace kept one day, the board day, adds a fifth word: the clause the note under the drawing
    adds, which names the loss of the day before that the ranking set aside, and tells the script to draw from the
    board day (#267). The file does not say which day was kept, but its counts do: one of the two recent steps is
    the gain, so where the day before's step is not, that day was set aside. Where it is, the drawing is as it was."""
    baseline = float(rounded(row["baseline"], 2))
    gained_stars, days = row["recent_stars"], row["recent_days"]
    reason = why(row)
    usual, own = figure(baseline, 2), times(days * baseline)
    sentence = (
        f"Over the 12 days before, its usual pace was {usual} stars a day. Over "
        f"{'the day kept' if days == 1 else 'the last 2 days'} it gained {figure(gained_stars, 0)}, where its own pace "
        f"would have given {own}" + (f": {reason['above']} above its own trend." if reason["above"] else ".")
    )
    words = [reason["gained"], f"At its own pace: {signed(own)}", f"Usual pace, {usual} a day", sentence]
    counts = row.get("star_history")
    if days == 1 and counts and counts[29] - counts[28] != gained_stars:
        loss = figure(counts[28] - counts[29], 0)
        words.append(f"The loss of {loss} the day before was set aside as bad data, so the line runs flat across it.")
    return [baseline, gained_stars, days], words
