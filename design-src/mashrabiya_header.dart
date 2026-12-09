import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../theme/app_colors.dart';

/// The mashrabiya band: a lattice of eight-point stars, octagons and the
/// diagonal straps that join them, drawn in a gold hairline and faded out
/// downward. Texture only: it sits behind the greeting and never carries
/// meaning, and the fade means it reads as the edge of a page rather than a
/// cropped rectangle.
class MashrabiyaHeader extends StatelessWidget {
  const MashrabiyaHeader({super.key, this.height = 168});

  final double height;

  @override
  Widget build(BuildContext context) {
    return IgnorePointer(
      child: ShaderMask(
        blendMode: BlendMode.dstIn,
        shaderCallback: (rect) => const LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: [Color(0xFFFFFFFF), Color(0xFFFFFFFF), Color(0x00FFFFFF)],
          stops: [0.0, 0.42, 1.0],
        ).createShader(rect),
        child: SizedBox(
          height: height,
          width: double.infinity,
          child: CustomPaint(
            painter: _MashrabiyaPainter(
              line: context.paletteGold.withValues(alpha: 0.30),
              mark: context.paletteBorderStrong.withValues(alpha: 0.45),
            ),
          ),
        ),
      ),
    );
  }
}

class _MashrabiyaPainter extends CustomPainter {
  _MashrabiyaPainter({required this.line, required this.mark});

  final Color line;
  final Color mark;

  static const double _cell = 58;

  @override
  void paint(Canvas canvas, Size size) {
    final stroke = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.1
      ..color = line;
    final soft = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 0.9
      ..color = mark;

    final cols = (size.width / _cell).ceil() + 1;
    final rows = (size.height / _cell).ceil() + 1;
    final r = _cell * 0.30;

    for (var row = 0; row < rows; row++) {
      for (var col = 0; col < cols; col++) {
        final cx = col * _cell + (row.isEven ? 0 : _cell / 2);
        final cy = row * _cell;

        // The octagon body of the panel.
        final oct = Path();
        for (var i = 0; i < 8; i++) {
          final a = math.pi / 8 + i * math.pi / 4;
          final p = Offset(cx + r * math.cos(a), cy + r * math.sin(a));
          if (i == 0) {
            oct.moveTo(p.dx, p.dy);
          } else {
            oct.lineTo(p.dx, p.dy);
          }
        }
        oct.close();
        canvas.drawPath(oct, stroke);

        // The eight-point star inside it.
        final star = Path();
        for (var i = 0; i < 16; i++) {
          final rad = i.isEven ? r * 0.92 : r * 0.46;
          final a = i * math.pi / 8;
          final p = Offset(cx + rad * math.cos(a), cy + rad * math.sin(a));
          if (i == 0) {
            star.moveTo(p.dx, p.dy);
          } else {
            star.lineTo(p.dx, p.dy);
          }
        }
        star.close();
        canvas.drawPath(star, soft);

        // The straps that tie one panel to the next.
        final dx = _cell / 2;
        final dy = _cell;
        canvas.drawLine(Offset(cx, cy - r), Offset(cx + dx, cy - r - dy * 0.0), soft);
        canvas.drawLine(Offset(cx, cy + r), Offset(cx + dx, cy + r), soft);
      }
    }
  }

  @override
  bool shouldRepaint(_MashrabiyaPainter old) =>
      old.line != line || old.mark != mark;
}

/// The player's name on the greeting.
///
/// When the name doesn't fit the width it has, it is cut in the middle with an
/// ellipsis instead of running past the edge: the first and last letters stay
/// readable, which is what a person needs to recognise their own name. A name
/// that fits is drawn untouched.
class GreetingName extends StatelessWidget {
  const GreetingName({super.key, required this.name, required this.style});

  final String name;
  final TextStyle? style;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) => Text(
        _fitted(name, style, constraints.maxWidth),
        maxLines: 1,
        softWrap: false,
        overflow: TextOverflow.clip,
        style: style,
      ),
    );
  }

  static const String _mark = '\u2026';

  static String _fitted(String value, TextStyle? style, double maxWidth) {
    if (value.isEmpty) return value;
    if (!maxWidth.isFinite || maxWidth <= 0) return value;

    if (_width(value, style) <= maxWidth) return value;

    // Shorten from the middle, one character at a time, until it fits.
    for (var keep = value.length - 1; keep > 1; keep--) {
      final head = (keep / 2).ceil();
      final tail = keep - head;
      final candidate =
          value.substring(0, head) + _mark + value.substring(value.length - tail);
      if (_width(candidate, style) <= maxWidth) return candidate;
    }
    return value.substring(0, 1) + _mark;
  }

  static double _width(String text, TextStyle? style) {
    final painter = TextPainter(
      text: TextSpan(text: text, style: style),
      textDirection: TextDirection.rtl,
      maxLines: 1,
    )..layout();
    return painter.width;
  }
}
