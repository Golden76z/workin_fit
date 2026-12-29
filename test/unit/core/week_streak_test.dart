import 'package:flutter_test/flutter_test.dart';
import 'package:workin_fit/core/utils/week_streak.dart';

void main() {
  // Tuesday.
  final DateTime now = DateTime(2026, 12, 29);

  test('no workout gives no streak', () {
    expect(
      computeWeekStreak(
        <DateTime>[],
        now,
      ),
      (current: 0, best: 0),
    );
  });

  test('several workouts in one week count once', () {
    expect(
      computeWeekStreak(
        <DateTime>[
          DateTime(2026, 12, 28),
          DateTime(2026, 12, 29),
        ],
        now,
      ),
      (current: 1, best: 1),
    );
  });

  test('an empty current week does not break the streak', () {
    expect(
      computeWeekStreak(
        <DateTime>[
          DateTime(2026, 12, 27),
          DateTime(2026, 12, 14),
        ],
        now,
      ),
      (current: 2, best: 2),
    );
  });

  test('a skipped week resets the current streak but keeps the best', () {
    expect(
      computeWeekStreak(
        <DateTime>[
          DateTime(2026, 11, 16),
          DateTime(2026, 11, 23),
          DateTime(2026, 11, 30),
          DateTime(2026, 12, 28),
        ],
        now,
      ),
      (current: 1, best: 3),
    );
  });

  test('weeks run from Monday to Sunday', () {
    expect(
      computeWeekStreak(
        <DateTime>[
          DateTime(2026, 12, 21),
          DateTime(2026, 12, 27),
        ],
        now,
      ),
      (current: 1, best: 1),
    );
  });
}
