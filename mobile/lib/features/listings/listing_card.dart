import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../core/format.dart';
import '../../core/labels.dart';
import '../../core/models/models.dart';
import '../../core/theme/app_theme.dart';
import '../../l10n/app_localizations.dart';
import '../../shared/widgets.dart';

/// A truck advertising spare capacity.
class ListingCard extends StatelessWidget {
  const ListingCard({super.key, required this.listing, this.onCancel});

  final VehicleListing listing;
  final VoidCallback? onCancel;

  @override
  Widget build(BuildContext context) {
    final l = L.of(context);
    final lc = Localizations.localeOf(context).languageCode;

    return InkWell(
      onTap: () => context.push('/listings/${listing.id}'),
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
                          listing.originCity,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            fontSize: 15,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                      const Padding(
                        padding: EdgeInsets.symmetric(horizontal: 6),
                        child: Icon(
                          Icons.arrow_forward,
                          size: 14,
                          color: AppTheme.route,
                        ),
                      ),
                      Flexible(
                        child: Text(
                          listing.destCity ?? l.listingAnyDestination,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            fontSize: 15,
                            fontWeight: FontWeight.w600,
                            color: listing.destCity == null
                                ? AppTheme.muted
                                : null,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
                if (listing.status != 'ACTIVE')
                  StatusPill(
                    label: Labels.listingStatus(context, listing.status),
                    tone: listing.status == 'BOOKED'
                        ? StatusTone.info
                        : StatusTone.neutral,
                  ),
              ],
            ),
            const SizedBox(height: 6),
            Text(
              [
                if (listing.plateNumber != null) listing.plateNumber,
                Labels.vehicleType(context, listing.vType),
                if (listing.carrierName != null) listing.carrierName,
              ].whereType<String>().join(' · '),
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(color: AppTheme.muted, fontSize: 12),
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
                      _Chip(text: Fmt.kg(listing.freeCapacityKg, locale: lc)),
                      _Chip(text: Fmt.m3(listing.freeVolumeM3, locale: lc)),
                      _Chip(text: Fmt.date(listing.availableFrom)),
                    ],
                  ),
                ),
                if (listing.pricePerKmUzs != null)
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      Text(
                        listing.currency == 'USD' && listing.pricePerKm != null
                            ? '\$${listing.pricePerKm!.toStringAsFixed(2)}'
                            // Not uzsShort: a per-km rate is a small
                            // number, and abbreviating 3 200 to "3 ming"
                            // throws away the 200.
                            : Fmt.uzs(listing.pricePerKmUzs!, locale: lc),
                        style: const TextStyle(
                          fontSize: 15,
                          fontWeight: FontWeight.w700,
                          color: AppTheme.accent,
                          fontFeatures: [FontFeature.tabularFigures()],
                        ),
                      ),
                      const Text(
                        '/ km',
                        style: TextStyle(color: AppTheme.muted, fontSize: 11),
                      ),
                    ],
                  ),
              ],
            ),
            if (onCancel != null && listing.status == 'ACTIVE') ...[
              const SizedBox(height: 8),
              Align(
                alignment: Alignment.centerRight,
                child: TextButton(
                  onPressed: onCancel,
                  child: Text(l.listingCancel),
                ),
              ),
            ],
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
