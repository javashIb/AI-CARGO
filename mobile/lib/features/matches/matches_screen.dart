import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/format.dart';
import '../../core/labels.dart';
import '../../core/models/models.dart';
import '../../core/providers.dart';
import '../../core/theme/app_theme.dart';
import '../../l10n/app_localizations.dart';
import '../../shared/widgets.dart';

/// Ranked trucks for one load, with the reasoning shown.
///
/// The engine's whole claim is that it can say *why*. So the score is never
/// alone on screen: every card carries the reason chips the engine emitted and
/// a bar per weighted component. A bare "79% match" is indistinguishable from
/// a number someone made up.
class MatchesScreen extends ConsumerWidget {
  const MatchesScreen({super.key, required this.loadId});

  final String loadId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = L.of(context);
    final lc = Localizations.localeOf(context).languageCode;
    final run = ref.watch(loadMatchesProvider(loadId));

    return Scaffold(
      appBar: AppBar(title: Text(l.matchTitle)),
      body: RefreshIndicator(
        onRefresh: () async => ref.invalidate(loadMatchesProvider(loadId)),
        child: run.when(
          loading: () => const SkeletonList(count: 3, height: 190),
          error: (error, _) => ErrorView(
            error: error,
            onRetry: () => ref.invalidate(loadMatchesProvider(loadId)),
          ),
          data: (data) => data.matches.isEmpty
              ? EmptyView(
                  icon: Icons.search_off, message: l.matchEmpty)
              : ListView.separated(
                  padding: const EdgeInsets.fromLTRB(16, 12, 16, 32),
                  itemCount: data.matches.length + 1,
                  separatorBuilder: (_, __) => const SizedBox(height: 12),
                  itemBuilder: (context, index) {
                    if (index == data.matches.length) {
                      // The engine's own numbers, so the ranking is not a
                      // black box either.
                      return Padding(
                        padding: const EdgeInsets.only(top: 8),
                        child: Text(
                          l.matchStats(
                            data.candidatesEvaluated,
                            data.elapsedMs.round(),
                          ),
                          textAlign: TextAlign.center,
                          style: const TextStyle(
                              color: AppTheme.muted, fontSize: 11),
                        ),
                      );
                    }
                    return _MatchCard(match: data.matches[index], locale: lc);
                  },
                ),
        ),
      ),
    );
  }
}

class _MatchCard extends StatelessWidget {
  const _MatchCard({required this.match, required this.locale});

  final LoadMatch match;
  final String locale;

  @override
  Widget build(BuildContext context) {
    final l = L.of(context);

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppTheme.surface,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(
          // Rank 1 earns the accent border; below that they compete on merit.
          color: match.rank == 1 ? AppTheme.accent : AppTheme.surfaceHigh,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 26,
                height: 26,
                alignment: Alignment.center,
                decoration: BoxDecoration(
                  color: match.rank == 1
                      ? AppTheme.accent
                      : AppTheme.surfaceHigh,
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Text(
                  '${match.rank}',
                  style: TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w700,
                    color: match.rank == 1 ? Colors.black : Colors.white,
                  ),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  match.carrierName,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                      fontSize: 15, fontWeight: FontWeight.w600),
                ),
              ),
              Text(
                '${(match.totalScore * 100).round()}%',
                style: const TextStyle(
                  fontSize: 17,
                  fontWeight: FontWeight.w700,
                  color: AppTheme.accent,
                  fontFeatures: [FontFeature.tabularFigures()],
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Text(
            [
              if (match.makeModel != null && match.makeModel!.isNotEmpty)
                match.makeModel!,
              match.plateNumber,
              Labels.vehicleType(context, match.vType),
              '★ ${match.carrierRating.toStringAsFixed(1)}',
            ].join(' · '),
            style: const TextStyle(color: AppTheme.muted, fontSize: 12),
          ),
          const SizedBox(height: 12),
          Wrap(
            spacing: 6,
            runSpacing: 6,
            children: [
              for (final key in match.explanation)
                _ReasonChip(
                  label: Labels.explanation(context, key),
                  // The backhaul reasons are the product's claim; they read
                  // differently from "within budget".
                  highlight: key.startsWith('BACKHAUL_') ||
                      key == 'ALREADY_RETURNING_EMPTY',
                ),
            ],
          ),
          const SizedBox(height: 14),
          Row(
            children: [
              Expanded(
                child: _Metric(
                  label: l.matchDeadhead,
                  value: Fmt.km(match.deadheadKm, locale: locale),
                ),
              ),
              Expanded(
                child: _Metric(
                  label: l.matchTotalKm,
                  value: Fmt.km(match.totalKm, locale: locale),
                ),
              ),
              Expanded(
                child: _Metric(
                  label: l.matchSuggested,
                  value: Fmt.uzsShort(match.suggestedPriceUzs, locale: locale),
                  tone: AppTheme.accent,
                ),
              ),
            ],
          ),
          if (match.breakdown.isNotEmpty) ...[
            const SizedBox(height: 14),
            Text(l.matchBreakdown,
                style: const TextStyle(color: AppTheme.muted, fontSize: 11)),
            const SizedBox(height: 8),
            for (final entry in match.breakdown.entries)
              _ScoreBar(
                label: Labels.scoreComponent(context, entry.key),
                // Contributions are already weighted, so they sum to the total
                // score; scaling by the largest keeps short bars readable.
                fraction: match.totalScore <= 0
                    ? 0
                    : (entry.value / match.totalScore).clamp(0.0, 1.0),
                value: entry.value,
              ),
          ],
        ],
      ),
    );
  }
}

class _ReasonChip extends StatelessWidget {
  const _ReasonChip({required this.label, required this.highlight});

  final String label;
  final bool highlight;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
      decoration: BoxDecoration(
        color: highlight
            ? AppTheme.accent.withValues(alpha: 0.14)
            : AppTheme.surfaceHigh,
        borderRadius: BorderRadius.circular(7),
        border: highlight
            ? Border.all(color: AppTheme.accent.withValues(alpha: 0.4))
            : null,
      ),
      child: Text(
        label,
        style: TextStyle(
          fontSize: 11,
          color: highlight ? AppTheme.accent : const Color(0xFFD4D4D8),
          fontWeight: highlight ? FontWeight.w600 : FontWeight.w400,
        ),
      ),
    );
  }
}

class _Metric extends StatelessWidget {
  const _Metric({required this.label, required this.value, this.tone});

  final String label;
  final String value;
  final Color? tone;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label,
            style: const TextStyle(color: AppTheme.muted, fontSize: 10)),
        const SizedBox(height: 2),
        Text(
          value,
          style: TextStyle(
            fontSize: 13,
            fontWeight: FontWeight.w600,
            color: tone,
            fontFeatures: const [FontFeature.tabularFigures()],
          ),
        ),
      ],
    );
  }
}

class _ScoreBar extends StatelessWidget {
  const _ScoreBar({
    required this.label,
    required this.fraction,
    required this.value,
  });

  final String label;
  final double fraction;
  final double value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 6),
      child: Row(
        children: [
          SizedBox(
            width: 96,
            child: Text(label,
                style: const TextStyle(fontSize: 11, color: AppTheme.muted)),
          ),
          Expanded(
            child: ClipRRect(
              borderRadius: BorderRadius.circular(3),
              child: LinearProgressIndicator(
                value: fraction,
                minHeight: 5,
                backgroundColor: AppTheme.surfaceHigh,
                valueColor: const AlwaysStoppedAnimation(AppTheme.route),
              ),
            ),
          ),
          const SizedBox(width: 8),
          SizedBox(
            width: 34,
            child: Text(
              value.toStringAsFixed(2),
              textAlign: TextAlign.right,
              style: const TextStyle(
                fontSize: 11,
                color: AppTheme.muted,
                fontFeatures: [FontFeature.tabularFigures()],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
