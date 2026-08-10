import 'package:flutter/material.dart';

import '../../core/format.dart';
import '../../core/labels.dart';
import '../../core/models/models.dart';
import '../../core/theme/app_theme.dart';
import '../../shared/widgets.dart';

/// One cargo load in a list.
///
/// The lane and the money are the two things a driver scans for, so they get
/// the top line and the largest type. Everything else is supporting detail.
class LoadCard extends StatelessWidget {
  const LoadCard({
    super.key,
    required this.load,
    this.onTap,
    this.showStatus = false,
  });

  final CargoLoad load;
  final VoidCallback? onTap;
  final bool showStatus;

  @override
  Widget build(BuildContext context) {
    final lc = Localizations.localeOf(context).languageCode;
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(14),
      child: Container(
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: AppTheme.surface,
          borderRadius: BorderRadius.circular(14),
          border: Border.all(color: AppTheme.surfaceHigh),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Row(
                    children: [
                      Flexible(
                        child: Text(
                          load.pickupCity,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
                        ),
                      ),
                      const Padding(
                        padding: EdgeInsets.symmetric(horizontal: 6),
                        child: Icon(Icons.arrow_forward, size: 14, color: AppTheme.route),
                      ),
                      Flexible(
                        child: Text(
                          load.dropoffCity,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
                        ),
                      ),
                    ],
                  ),
                ),
                if (showStatus)
                  StatusPill(
                    label: Labels.loadStatus(context, load.status),
                    tone: switch (load.status) {
                      'DELIVERED' => StatusTone.positive,
                      'IN_TRANSIT' => StatusTone.info,
                      'CANCELLED' || 'EXPIRED' => StatusTone.negative,
                      'MATCHED' => StatusTone.warning,
                      _ => StatusTone.neutral,
                    },
                  ),
              ],
            ),
            const SizedBox(height: 4),
            Text(
              load.title,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(color: AppTheme.muted, fontSize: 13),
            ),
            const SizedBox(height: 12),
            Row(
              crossAxisAlignment: CrossAxisAlignment.end,
              children: [
                Expanded(
                  child: Wrap(
                    spacing: 6,
                    runSpacing: 6,
                    children: [
                      _Chip(text: Fmt.kg(load.weightKg, locale: lc)),
                      _Chip(text: Fmt.km(load.routeKm, locale: lc)),
                      _Chip(text: Labels.cargoType(context, load.cargoType)),
                    ],
                  ),
                ),
                const SizedBox(width: 8),
                Column(
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    Text(
                      Fmt.uzsShort(load.budgetMaxUzs, locale: lc),
                      style: const TextStyle(
                        fontSize: 17,
                        fontWeight: FontWeight.w700,
                        color: AppTheme.accent,
                        fontFeatures: [FontFeature.tabularFigures()],
                      ),
                    ),
                    Text(
                      Fmt.date(load.pickupFrom),
                      style: const TextStyle(color: AppTheme.muted, fontSize: 11),
                    ),
                  ],
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _Chip extends StatelessWidget {
  const _Chip({required this.text});

  final String text;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(
        color: AppTheme.surfaceHigh,
        borderRadius: BorderRadius.circular(6),
      ),
      child: Text(
        text,
        style: const TextStyle(fontSize: 11, color: Color(0xFFD4D4D8)),
      ),
    );
  }
}
