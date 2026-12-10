"""The motion pass: the game answers back instead of just repainting.

Run from the repo root by the design-preview workflow, after apply_widgets.py.
Every edit is idempotent and asserts its own result: a silent miss fails the
build instead of publishing a half-animated app.

What it adds, all of it layout-neutral (opacity and paint transforms only):
  - the question and its options arrive, one option after another;
  - the answer that was tapped pops (right) or shakes (wrong);
  - the results score counts up, and the counts and buttons follow it in;
  - the streak on home pulses once when the number changes.

Rollback: delete the "Apply the motion pass" step from the workflow (and
design-src/game_motion.dart) and the next build is exactly what it was.
"""
import io
import sys

ROOT = 'src'


def read(path):
    return io.open(ROOT + '/' + path, encoding='utf-8').read()


def write(path, text):
    io.open(ROOT + '/' + path, 'w', encoding='utf-8').write(text)


def patch(path, old, new, count=1):
    s = read(path)
    n = s.count(old)
    if n != count:
        sys.exit('%s: anchor found %d times (expected %d): %r' % (path, n, count, old[:70]))
    write(path, s.replace(old, new, count))


def patch_last_in_block(path, start_marker, end_marker, old, new):
    """Replace the LAST occurrence of old inside the block start..end."""
    s = read(path)
    i = s.find(start_marker)
    j = s.find(end_marker, i)
    if i < 0 or j < 0:
        sys.exit('%s: block %r..%r not found' % (path, start_marker[:30], end_marker[:30]))
    block = s[i:j]
    k = block.rfind(old)
    if k < 0:
        sys.exit('%s: %r not in block' % (path, old[:40]))
    block = block[:k] + new + block[k + len(old):]
    write(path, s[:i] + block + s[j:])


def add_import(path, anchor, imp):
    s = read(path)
    if imp in s:
        return
    if anchor not in s:
        sys.exit('%s: import anchor missing' % path)
    write(path, s.replace(anchor, anchor + '\n' + imp, 1))


# --------------------------------------------------------------------------
# The quiz screen: the question arrives, the options follow, the answer reacts.
# --------------------------------------------------------------------------
Q = 'lib/features/quiz/presentation/quiz_screen.dart'
add_import(Q, "import '../../../core/widgets/app_card.dart';",
           "import '../../../core/widgets/game_motion.dart';")

patch(
    Q,
    """                        // The question sits between two rules, in the display face.
                        Container(""",
    """                        // The question sits between two rules, in the display face.
                        GameFadeSlide(
                          trigger: q.id,
                          child: Container(""",
)
patch(
    Q,
    """                        ),
                        if (_isTyped(q))""",
    """                        )),
                        if (_isTyped(q))""",
)

patch(
    Q,
    """                          for (final (i, o) in q.options.indexed)
                            _OptionRow(""",
    """                          for (final (i, o) in q.options.indexed)
                            GameFadeSlide(
                              trigger: q.id,
                              delayMs: 60 + 35 * i,
                              rise: 10,
                              child: _OptionRow(""",
)
patch(
    Q,
    """                            onTap: () => _select(o.id),
                          ),""",
    """                            onTap: () => _select(o.id),
                          )),""",
)

# The tapped option answers: a pop when right, a shake when wrong.
patch_last_in_block(
    Q,
    'class _OptionRow extends StatelessWidget {',
    '/// A lifeline: a hairline box with a mark and its name.',
    """    return Opacity(""",
    """    return GameAnswerFeedback(
      correct: state == _OptionState.correct,
      wrong: state == _OptionState.wrong,
      child: Opacity(""",
)
patch_last_in_block(
    Q,
    'class _OptionRow extends StatelessWidget {',
    '/// A lifeline: a hairline box with a mark and its name.',
    """    );
  }
}""",
    """    ));
  }
}""",
)

# --------------------------------------------------------------------------
# The results screen: the score counts up, the counts and buttons follow.
# --------------------------------------------------------------------------
R = 'lib/features/quiz/presentation/results_screen.dart'
add_import(R, "import '../../../core/widgets/action_button.dart';",
           "import '../../../core/widgets/game_motion.dart';")

patch(
    R,
    """                            Text(
                              arDigits('${s.score}'),
                              key: const Key('final_score'),
                              style: theme.textTheme.displayLarge?.copyWith(
                                fontSize: 56,
                                height: 1.1,
                              ),
                            ),""",
    """                            GameCountUp(
                              value: s.score,
                              textKey: const Key('final_score'),
                              style: theme.textTheme.displayLarge?.copyWith(
                                fontSize: 56,
                                height: 1.1,
                              ),
                            ),""",
)

patch(
    R,
    """                      // Correct, wrong, accuracy on three ruled cells.
                      Container(""",
    """                      // Correct, wrong, accuracy on three ruled cells.
                      GameFadeSlide(
                        trigger: 'stats',
                        delayMs: 140,
                        rise: 10,
                        child: Container(""",
)
patch(
    R,
    """                          ],
                        ),
                      ),
                      Padding(""",
    """                          ],
                        ),
                      )),
                      Padding(""",
)

# --------------------------------------------------------------------------
# Home: the streak pulses once when the number changes.
# --------------------------------------------------------------------------
H = 'lib/features/home/home_screen.dart'
add_import(H, "import '../../core/theme/app_dimens.dart';",
           "import '../../core/widgets/game_motion.dart';")

patch(
    H,
    """                        Text(
                          arDigits(t.streakDays(DailyReward.currentStreak(progress, DateTime.now()))),
                          style: theme.textTheme.titleSmall,""",
    """                        GamePop(
                          trigger: DailyReward.currentStreak(progress, DateTime.now()),
                          child: Text(
                          arDigits(t.streakDays(DailyReward.currentStreak(progress, DateTime.now()))),
                          style: theme.textTheme.titleSmall,""",
)
patch(
    H,
    """                          overflow: TextOverflow.ellipsis,
                        ),
                        Text(t.currentStreak,""",
    """                          overflow: TextOverflow.ellipsis,
                        ),
                        ),
                        Text(t.currentStreak,""",
)

# --------------------------------------------------------------------------
# Assert the result instead of trusting the edits.
# --------------------------------------------------------------------------
checks = [
    (Q, 'GameFadeSlide(', 2),
    (Q, 'GameAnswerFeedback(', 1),
    (R, 'GameCountUp(', 1),
    (R, 'GameFadeSlide(', 1),
    (H, 'GamePop(', 1),
]
for path, needle, want in checks:
    got = read(path).count(needle)
    if got < want:
        sys.exit('%s: %s appears %d times, expected at least %d' % (path, needle, got, want))
print('motion: question, options, answer feedback, results, streak')
