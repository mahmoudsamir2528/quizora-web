import 'package:flutter/material.dart';

/// One page transition for the whole app: the incoming screen fades in while
/// it lifts a few pixels, so moving between screens reads as a page turning
/// rather than a jump. Short enough that it never delays a tap.
class MashrabiyaPageTransitionsBuilder extends PageTransitionsBuilder {
  const MashrabiyaPageTransitionsBuilder();

  @override
  Widget buildTransitions<T>(
    PageRoute<T> route,
    BuildContext context,
    Animation<double> animation,
    Animation<double> secondaryAnimation,
    Widget child,
  ) {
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
  }
}

/// Applied to every platform so the web build and the phones move alike.
const Map<TargetPlatform, PageTransitionsBuilder> mashrabiyaPageTransitions =
    <TargetPlatform, PageTransitionsBuilder>{
  TargetPlatform.android: MashrabiyaPageTransitionsBuilder(),
  TargetPlatform.iOS: MashrabiyaPageTransitionsBuilder(),
  TargetPlatform.linux: MashrabiyaPageTransitionsBuilder(),
  TargetPlatform.macOS: MashrabiyaPageTransitionsBuilder(),
  TargetPlatform.windows: MashrabiyaPageTransitionsBuilder(),
  TargetPlatform.fuchsia: MashrabiyaPageTransitionsBuilder(),
};
