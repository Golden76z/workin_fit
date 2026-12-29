/// Consecutive calendar weeks (Monday to Sunday) with at least one workout.
///
/// The current week only counts once it has a workout, but an empty current
/// week does not break the streak: the user still has time to train.
({int current, int best}) computeWeekStreak(
  Iterable<DateTime> workoutDates,
  DateTime now,
) {
  final Set<int> weeks = workoutDates.map(_weekIndex).toSet();
  final int thisWeek = _weekIndex(now);

  int current = 0;
  int week = weeks.contains(thisWeek) ? thisWeek : thisWeek - 1;
  while (weeks.contains(week)) {
    current++;
    week--;
  }

  final List<int> sorted = weeks.toList()..sort();
  int best = 0;
  int run = 0;
  int? previous;
  for (final int index in sorted) {
    run = previous != null && index == previous + 1 ? run + 1 : 1;
    if (run > best) best = run;
    previous = index;
  }

  return (current: current, best: best);
}

/// Number of the week since the epoch. Uses UTC so that daylight saving
/// changes cannot shift a day. 1970-01-01 was a Thursday, hence the offset.
int _weekIndex(DateTime date) {
  final int days = DateTime.utc(date.year, date.month, date.day)
      .difference(DateTime.utc(1970))
      .inDays;
  return (days + 3) ~/ 7;
}
