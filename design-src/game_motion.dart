import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../format/digits.dart';

/// A screen element that arrives instead of appearing: a short fade with a
/// small lift, replayed whenever [trigger] changes (a new question, a new
/// screen state). Layout-neutral: only opacity and a paint transform move, so
/// nothing below it re-measures while it plays.
class GameFadeSlide extends StatefulWidget {
  const GameFadeSlide({
    super.key,
    required this.child,
    this.trigger,
    this.delayMs = 0,
    this.rise = 14,
    this.durationMs = 260,
  });

  final Widget child;
  final Object? trigger;
  final int delayMs;
  final double rise;
  final int durationMs;

  @override
  State<GameFadeSlide> createState() => _GameFadeSlideState();
}

class _GameFadeSlideState extends State<GameFadeSlide>
    with SingleTickerProviderStateMixin {
  late final AnimationController _c = AnimationController(
    vsync: this,
    duration: Duration(milliseconds: widget.durationMs),
  );
  late final Animation<double> _curve = CurvedAnimation(
    parent: _c,
    curve: Curves.easeOutCubic,
  );
  Timer? _delay;

  @override
  void initState() {
    super.initState();
    _start();
  }

  void _start() {
    _delay?.cancel();
    _c.value = 0;
    if (widget.delayMs <= 0) {
      _c.forward();
      return;
    }
    _delay = Timer(Duration(milliseconds: widget.delayMs), () {
      if (mounted) _c.forward();
    });
  }

  @override
  void didUpdateWidget(covariant GameFadeSlide old) {
    super.didUpdateWidget(old);
    if (old.trigger != widget.trigger) _start();
  }

  @override
  void dispose() {
    _delay?.cancel();
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _curve,
      builder: (context, child) {
        final t = _curve.value;
        return Opacity(
          opacity: t.clamp(0.0, 1.0),
          child: Transform.translate(
            offset: Offset(0, (1 - t) * widget.rise),
            child: child,
          ),
        );
      },
      child: widget.child,
    );
  }
}

/// The answer that was tapped answers back: a small pop when it is right, a
/// short shake when it is wrong. Both settle in a quarter second so the next
/// tap is never waiting on it.
class GameAnswerFeedback extends StatefulWidget {
  const GameAnswerFeedback({
    super.key,
    required this.child,
    this.correct = false,
    this.wrong = false,
  });

  final Widget child;
  final bool correct;
  final bool wrong;

  @override
  State<GameAnswerFeedback> createState() => _GameAnswerFeedbackState();
}

class _GameAnswerFeedbackState extends State<GameAnswerFeedback>
    with SingleTickerProviderStateMixin {
  late final AnimationController _c = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 320),
  );

  @override
  void initState() {
    super.initState();
    _sync();
  }

  void _sync() {
    if (widget.correct || widget.wrong) {
      _c.forward(from: 0);
    }
  }

  @override
  void didUpdateWidget(covariant GameAnswerFeedback old) {
    super.didUpdateWidget(old);
    if ((old.correct != widget.correct) || (old.wrong != widget.wrong)) {
      _sync();
    }
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _c,
      builder: (context, child) {
        final t = _c.value;
        if (widget.wrong && t > 0 && t < 1) {
          // Three quick passes, decaying: a head shake, not a wobble.
          final dx = math.sin(t * math.pi * 6) * 6 * (1 - t);
          return Transform.translate(offset: Offset(dx, 0), child: child);
        }
        if (widget.correct && t > 0 && t < 1) {
          final s = 1 + 0.035 * math.sin(t * math.pi);
          return Transform.scale(scale: s, child: child);
        }
        return child!;
      },
      child: widget.child,
    );
  }
}

/// A number that counts to its value instead of landing on it: the score on the
/// results screen arrives the way a scoreboard does.
class GameCountUp extends StatelessWidget {
  const GameCountUp({
    super.key,
    required this.value,
    this.style,
    this.durationMs = 700,
    this.textKey,
  });

  final int value;
  final TextStyle? style;
  final int durationMs;
  final Key? textKey;

  @override
  Widget build(BuildContext context) {
    return TweenAnimationBuilder<double>(
      tween: Tween<double>(begin: 0, end: value.toDouble()),
      duration: Duration(milliseconds: durationMs),
      curve: Curves.easeOutCubic,
      builder: (context, v, _) => Text(
        arDigits('${v.round()}'),
        key: textKey,
        style: style,
      ),
    );
  }
}

/// A value that has just changed gets one pulse, then rests. Used for the
/// streak: it should feel like it landed, not like it is blinking.
class GamePop extends StatefulWidget {
  const GamePop({super.key, required this.child, this.trigger});

  final Widget child;
  final Object? trigger;

  @override
  State<GamePop> createState() => _GamePopState();
}

class _GamePopState extends State<GamePop> with SingleTickerProviderStateMixin {
  late final AnimationController _c = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 420),
  );

  @override
  void initState() {
    super.initState();
    _c.value = 1;
  }

  @override
  void didUpdateWidget(covariant GamePop old) {
    super.didUpdateWidget(old);
    if (old.trigger != widget.trigger) {
      _c.forward(from: 0);
    }
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _c,
      builder: (context, child) {
        final t = _c.value;
        final scale = t >= 1 ? 1.0 : 1 + 0.10 * math.sin(t * math.pi);
        return Transform.scale(scale: scale, child: child);
      },
      child: widget.child,
    );
  }
}
