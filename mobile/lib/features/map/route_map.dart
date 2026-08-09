import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';

import '../../core/theme/app_theme.dart';

/// A route drawn over CARTO's dark raster tiles.
///
/// CARTO rather than a vector style with an API key: CLAUDE.md §2 fixed that
/// choice for the web app, and matching it here means no key to provision, no
/// per-request billing, and a map that looks the same in both products.
///
/// The line is straight because the platform has no road routing — distances
/// are haversine × 1.32, and drawing a fake curved road would imply a precision
/// the numbers underneath do not have.
class RouteMap extends StatelessWidget {
  const RouteMap({
    super.key,
    required this.points,
    this.currentPosition,
    this.interactive = true,
  });

  final List<LatLng> points;
  final LatLng? currentPosition;
  final bool interactive;

  @override
  Widget build(BuildContext context) {
    if (points.isEmpty) return const SizedBox.shrink();

    final bounds = LatLngBounds.fromPoints([...points, if (currentPosition != null) currentPosition!]);

    return FlutterMap(
      options: MapOptions(
        initialCameraFit: CameraFit.bounds(
          bounds: bounds,
          padding: const EdgeInsets.all(48),
        ),
        interactionOptions: InteractionOptions(
          flags: interactive ? InteractiveFlag.all & ~InteractiveFlag.rotate : InteractiveFlag.none,
        ),
      ),
      children: [
        TileLayer(
          urlTemplate: 'https://basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png',
          subdomains: const ['a', 'b', 'c'],
          retinaMode: RetinaMode.isHighDensity(context),
          userAgentPackageName: 'uz.aicargo.ai_cargo',
        ),
        if (points.length > 1)
          PolylineLayer(
            polylines: [
              Polyline(
                points: points,
                strokeWidth: 3,
                color: AppTheme.route,
              ),
            ],
          ),
        MarkerLayer(
          markers: [
            if (points.isNotEmpty)
              Marker(
                point: points.first,
                width: 28,
                height: 28,
                child: const _Pin(color: AppTheme.accent, icon: Icons.circle),
              ),
            if (points.length > 1)
              Marker(
                point: points.last,
                width: 28,
                height: 28,
                child: const _Pin(color: AppTheme.warning, icon: Icons.place),
              ),
            if (currentPosition != null)
              Marker(
                point: currentPosition!,
                width: 34,
                height: 34,
                child: const _Pin(color: AppTheme.route, icon: Icons.local_shipping),
              ),
          ],
        ),
      ],
    );
  }
}

class _Pin extends StatelessWidget {
  const _Pin({required this.color, required this.icon});

  final Color color;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        color: AppTheme.background,
        shape: BoxShape.circle,
        border: Border.all(color: color, width: 2),
      ),
      child: Icon(icon, color: color, size: 14),
    );
  }
}
