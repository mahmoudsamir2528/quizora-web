import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

/// One page transition for the whole app: the new screen fades in while it
/// lifts a few pixels, so a move between screens reads as a page turning
/// rather than a jump. Short enough that it never delays a tap.
CustomTransitionPage<void> mashrabiyaPage(Widget child) {
  return CustomTransitionPage<void>(
    key: ValueKey<int>(child.hashCode),
    child: child,
    transitionDuration: const Duration(milliseconds: 380),
    reverseTransitionDuration: const Duration(milliseconds: 260),
    transitionsBuilder: (context, animation, secondaryAnimation, child) {
      final curved = CurvedAnimation(
        parent: animation,
        curve: Curves.easeOutCubic,
        reverseCurve: Curves.easeInCubic,
      );
      return FadeTransition(
        opacity: curved,
        child: SlideTransition(
          position: Tween<Offset>(
            begin: const Offset(0, 0.035),
            end: Offset.zero,
          ).animate(curved),
          child: child,
        ),
      );
    },
  );
}
