import 'package:flutter/material.dart';

import '../core/network/api_exception.dart';
import '../core/theme/app_theme.dart';
import '../l10n/app_localizations.dart';

/// A failure the user can act on.
///
/// Every list and detail screen routes its errors here, so "no internet" looks
/// the same everywhere and always offers the same way out. Retry is offered
/// only when retrying could plausibly work — showing it for "you are not
/// verified" invites the user to hammer a button that will never succeed.
class ErrorView extends StatelessWidget {
  const ErrorView({super.key, required this.error, this.onRetry});

  final Object error;
  final VoidCallback? onRetry;

  @override
  Widget build(BuildContext context) {
    final l = L.of(context);
    final api = error is ApiException ? error as ApiException : null;
    final message = api?.localized(context) ?? l.errorGeneric;
    final canRetry = onRetry != null && (api?.isRetryable ?? true);

    return Center(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.cloud_off_rounded, size: 44, color: AppTheme.muted),
            const SizedBox(height: 16),
            Text(
              message,
              textAlign: TextAlign.center,
              style: const TextStyle(color: AppTheme.muted, height: 1.4),
            ),
            if (canRetry) ...[
              const SizedBox(height: 20),
              OutlinedButton.icon(
                onPressed: onRetry,
                icon: const Icon(Icons.refresh_rounded, size: 18),
                label: Text(l.actionRetry),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

/// An empty result, which is not an error and must not look like one.
class EmptyView extends StatelessWidget {
  const EmptyView({super.key, required this.message, this.icon, this.action});

  final String message;
  final IconData? icon;
  final Widget? action;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon ?? Icons.inbox_rounded, size: 44, color: AppTheme.muted),
            const SizedBox(height: 16),
            Text(
              message,
              textAlign: TextAlign.center,
              style: const TextStyle(color: AppTheme.muted, height: 1.4),
            ),
            if (action != null) ...[const SizedBox(height: 20), action!],
          ],
        ),
      ),
    );
  }
}

/// Skeleton rows, never a spinner.
///
/// A list that flashes a spinner then snaps to content reads as slower than one
/// that shows its shape immediately, even when the wait is identical.
class SkeletonList extends StatefulWidget {
  const SkeletonList({
    super.key,
    this.count = 5,
    this.height = 96,
    this.nested = false,
  });

  final int count;
  final double height;

  /// Set when this sits inside another scroll view. A ListView inside a
  /// ListView is handed unbounded height and throws, which takes the whole
  /// surrounding list down with it — the symptom is a screen that renders its
  /// app bar and then nothing at all.
  final bool nested;

  @override
  State<SkeletonList> createState() => _SkeletonListState();
}

class _SkeletonListState extends State<SkeletonList>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 1100),
  )..repeat(reverse: true);

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return ListView.separated(
      padding: const EdgeInsets.all(16),
      shrinkWrap: widget.nested,
      physics: widget.nested ? const NeverScrollableScrollPhysics() : null,
      itemCount: widget.count,
      separatorBuilder: (_, __) => const SizedBox(height: 12),
      itemBuilder: (_, __) => AnimatedBuilder(
        animation: _controller,
        builder: (context, _) => Container(
          height: widget.height,
          decoration: BoxDecoration(
            color: Color.lerp(AppTheme.surface, AppTheme.surfaceHigh, _controller.value),
            borderRadius: BorderRadius.circular(14),
          ),
        ),
      ),
    );
  }
}

/// A coloured status pill. One place decides what each state looks like, so
/// "approved" is the same green on every screen.
class StatusPill extends StatelessWidget {
  const StatusPill({super.key, required this.label, required this.tone});

  final String label;
  final StatusTone tone;

  @override
  Widget build(BuildContext context) {
    final color = switch (tone) {
      StatusTone.positive => AppTheme.accent,
      StatusTone.warning => AppTheme.warning,
      StatusTone.negative => AppTheme.danger,
      StatusTone.info => AppTheme.route,
      StatusTone.neutral => AppTheme.muted,
    };
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.14),
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: color.withValues(alpha: 0.4)),
      ),
      child: Text(
        label,
        style: TextStyle(color: color, fontSize: 11, fontWeight: FontWeight.w600),
      ),
    );
  }
}

enum StatusTone { positive, warning, negative, info, neutral }

/// A labelled figure for the dashboard tiles.
class StatTile extends StatelessWidget {
  const StatTile({super.key, required this.label, required this.value, this.tone});

  final String label;
  final String value;
  final Color? tone;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      decoration: BoxDecoration(
        color: AppTheme.surface,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: AppTheme.surfaceHigh),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            value,
            style: TextStyle(
              fontSize: 22,
              fontWeight: FontWeight.w700,
              color: tone ?? Colors.white,
              fontFeatures: const [FontFeature.tabularFigures()],
            ),
          ),
          const SizedBox(height: 2),
          Text(label, style: const TextStyle(fontSize: 11, color: AppTheme.muted)),
        ],
      ),
    );
  }
}

/// The banner a guest sees above content they can look at but not act on.
class GuestBanner extends StatelessWidget {
  const GuestBanner({super.key, required this.onSignUp});

  final VoidCallback onSignUp;

  @override
  Widget build(BuildContext context) {
    final l = L.of(context);
    return Container(
      margin: const EdgeInsets.fromLTRB(16, 12, 16, 0),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: AppTheme.warning.withValues(alpha: 0.10),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: AppTheme.warning.withValues(alpha: 0.35)),
      ),
      child: Row(
        children: [
          const Icon(Icons.visibility_outlined, color: AppTheme.warning, size: 20),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(l.guestBannerTitle,
                    style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13)),
                const SizedBox(height: 2),
                Text(l.guestBannerBody,
                    style: const TextStyle(color: AppTheme.muted, fontSize: 12)),
              ],
            ),
          ),
          TextButton(onPressed: onSignUp, child: Text(l.guestSignUp)),
        ],
      ),
    );
  }
}

/// Show an API failure as a snackbar, in the user's language.
void showApiError(BuildContext context, Object error) {
  final message = error is ApiException
      ? error.localized(context)
      : L.of(context).errorGeneric;
  ScaffoldMessenger.of(context)
    ..clearSnackBars()
    ..showSnackBar(
      SnackBar(content: Text(message), backgroundColor: AppTheme.danger.withValues(alpha: 0.9)),
    );
}

void showSuccess(BuildContext context, String message) {
  ScaffoldMessenger.of(context)
    ..clearSnackBars()
    ..showSnackBar(SnackBar(content: Text(message)));
}
