import 'package:ai_cargo/core/format.dart';
import 'package:ai_cargo/core/models/models.dart';
import 'package:ai_cargo/core/config/env.dart';
import 'package:ai_cargo/core/labels.dart';
import 'package:ai_cargo/core/network/api_exception.dart';
import 'package:ai_cargo/l10n/app_localizations.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';

/// Unit tests for the pure logic the UI depends on.
///
/// Widget tests are deliberately absent: every screen in this app is a view
/// over a live API, so a widget test would be a test of a mock. The parts worth
/// pinning down are the ones with rules of their own — number formatting the
/// user reads, and JSON parsing that must survive a payload it does not
/// recognise.
void main() {
  group('Fmt', () {
    test('groups sums with a narrow no-break space, never a comma', () {
      // A comma reads as a decimal separator locally and would change the
      // number by three orders of magnitude. The separator is pinned rather
      // than taken from intl's locale data, which has changed between versions.
      const sep = Fmt.groupSeparator;
      expect(Fmt.uzs(12400000), "12${sep}400${sep}000 so'm");
      expect(Fmt.uzs(12400000), isNot(contains(',')));
    });

    test('shortens large sums for dashboard tiles', () {
      expect(Fmt.uzsShort(2400000), '2.4 mln');
      expect(Fmt.uzsShort(45000), '45 ming');
    });

    test('renders tonnes once a load is over 1000 kg', () {
      expect(Fmt.kg(18000), '18 t');
      expect(Fmt.kg(850), '850 kg');
    });
  });

  group('Fmt localisation', () {
    test('magnitude words follow the language', () {
      // These were hardcoded Uzbek, so Russian users read "3.0 mln".
      expect(Fmt.uzsShort(3000000, locale: 'uz'), contains('mln'));
      expect(Fmt.uzsShort(3000000, locale: 'ru'), contains('млн'));
      expect(Fmt.uzsShort(3000000, locale: 'en'), contains('M'));
      expect(Fmt.uzsShort(45000, locale: 'ru'), contains('тыс.'));
    });

    test('distance and mass units follow the language', () {
      expect(Fmt.km(581, locale: 'ru'), contains('км'));
      expect(Fmt.km(581, locale: 'en'), contains('km'));
      expect(Fmt.kg(18000, locale: 'ru'), contains('т'));
      expect(Fmt.kg(850, locale: 'ru'), contains('кг'));
    });

    test('the currency name follows the language', () {
      expect(Fmt.uzs(12400000, locale: 'ru'), contains('сум'));
      expect(Fmt.uzs(12400000, locale: 'uz'), contains("so'm"));
    });

    test('an unknown locale falls back to Uzbek rather than throwing', () {
      expect(Fmt.km(100, locale: 'de'), contains('km'));
    });

    test('exact sums are never abbreviated', () {
      // uzs is what every screen where a price is compared or agreed uses.
      // 3 200 must not become "3 ming" — that silently drops 200.
      expect(Fmt.uzs(3200, locale: 'uz'), startsWith('3'));
      expect(Fmt.uzs(3200, locale: 'uz'), contains('200'));
    });
  });

  group('AppUser', () {
    test('carrier wins over shipper when an account holds both', () {
      // The driver view is the more specialised one: a dispatcher who also
      // ships can switch, but a driver shown a shipper dashboard is lost.
      final user = AppUser.fromJson(const {
        'id': '1',
        'phone': '+998901234567',
        'full_name': 'Test',
        'roles': ['SHIPPER', 'CARRIER'],
        'verification_status': 'APPROVED',
      });
      expect(user.primaryRole, 'CARRIER');
    });

    test('an unknown verification status degrades to draft, not a crash', () {
      final user = AppUser.fromJson(const {
        'id': '1',
        'phone': '+998901234567',
        'full_name': 'Test',
        'roles': ['CARRIER'],
        'verification_status': 'SOMETHING_NEW',
      });
      expect(user.verificationStatus, VerificationStatus.draft);
      expect(user.verificationStatus.canBid, isFalse);
    });
  });

  group('PaymentType', () {
    test('parses each wire value', () {
      expect(PaymentType.parse('BANK_TRANSFER'), PaymentType.bankTransfer);
      expect(PaymentType.parse('DEFERRED'), PaymentType.deferred);
    });

    test('an unknown value falls back to cash rather than crashing', () {
      // The server may add a payment type before the app knows about it; a
      // list of loads must not blow up because of one unfamiliar row.
      expect(PaymentType.parse('CRYPTO'), PaymentType.cash);
      expect(PaymentType.parse(null), PaymentType.cash);
    });
  });

  group('CargoLoad', () {
    test('parses a payload with missing optional fields', () {
      // A field the app has not been taught about yet must never break a list.
      final load = CargoLoad.fromJson(const {
        'id': 'abc',
        'title': 'Paxta',
        'pickup_city': 'Tashkent',
        'dropoff_city': 'Bukhara',
      });
      expect(load.id, 'abc');
      expect(load.routeKm, 0);
      expect(load.pickup, isNull);
      expect(load.status, 'OPEN');
    });

    test('reads payment type and required body types', () {
      final load = CargoLoad.fromJson(const {
        'id': 'abc',
        'title': 't',
        'pickup_city': 'a',
        'dropoff_city': 'b',
        'payment_type': 'BANK_TRANSFER',
        'allowed_v_types': ['REEFER', 'ISOTHERMAL'],
      });
      expect(load.paymentType, PaymentType.bankTransfer);
      expect(load.allowedVTypes, ['REEFER', 'ISOTHERMAL']);
    });

    test('an empty required-body list means any trailer will do', () {
      final load = CargoLoad.fromJson(const {
        'id': 'abc',
        'title': 't',
        'pickup_city': 'a',
        'dropoff_city': 'b',
      });
      expect(load.allowedVTypes, isEmpty);
      expect(load.paymentType, PaymentType.cash);
    });

    test('a USD budget renders back as the figure the shipper typed', () {
      // The so'm value is canonical; the entered figure is derived from it, so
      // the two can never drift apart.
      final load = CargoLoad.fromJson(const {
        'id': 'abc',
        'title': 't',
        'pickup_city': 'a',
        'dropoff_city': 'b',
        'budget_min_uzs': 12650000,
        'budget_max_uzs': 15180000,
        'currency': 'USD',
        'fx_rate_to_uzs': 12650,
      });
      expect(load.budgetMinEntered, 1000);
      expect(load.budgetMaxEntered, 1200);
    });

    test('accepts numeric strings, which Postgres NUMERIC serialises as', () {
      final load = CargoLoad.fromJson(const {
        'id': 'abc',
        'title': 't',
        'pickup_city': 'a',
        'dropoff_city': 'b',
        'route_km': '612.40',
        'volume_m3': '72.00',
      });
      expect(load.routeKm, 612.4);
      expect(load.volumeM3, 72.0);
    });
  });

  group('Trip', () {
    // The payload nests load, vehicle and participants. Reading flat keys
    // silently produced "— → —" with no title, plate or map, on every trip.
    const payload = {
      'id': 't1',
      'status': 'ASSIGNED',
      'agreed_price_uzs': 2500000,
      'planned_km': 581.4,
      'load': {
        'title': 'Paxta tolasi',
        'pickup_city': 'Tashkent',
        'dropoff_city': 'Bukhara',
        'pickup': {'lat': 41.2995, 'lng': 69.2401},
        'dropoff': {'lat': 39.7747, 'lng': 64.4286},
      },
      'vehicle': {
        'plate_number': '95 G 188 DE',
        'v_type': 'TENT',
        'location': {'lat': 40.5, 'lng': 67.0},
      },
      'carrier': {'name': "Sardor Yo'ldoshev"},
      'shipper': {'name': 'Javohir Ibragimov'},
    };

    test('reads the load, vehicle and both participants out of the nesting', () {
      final trip = Trip.fromJson(Map<String, dynamic>.from(payload));

      expect(trip.pickupCity, 'Tashkent');
      expect(trip.dropoffCity, 'Bukhara');
      expect(trip.loadTitle, 'Paxta tolasi');
      expect(trip.plateNumber, '95 G 188 DE');
      expect(trip.vType, 'TENT');
      expect(trip.carrierName, "Sardor Yo'ldoshev");
      expect(trip.shipperName, 'Javohir Ibragimov');
      expect(trip.pickup?.lat, 41.2995);
      expect(trip.currentPosition?.lng, 67.0);
    });

    test('survives a payload with the nested objects missing', () {
      final trip = Trip.fromJson({'id': 't2', 'status': 'DELIVERED'});

      expect(trip.pickupCity, isNull);
      expect(trip.plateNumber, isNull);
      expect(trip.pickup, isNull);
      expect(trip.agreedPriceUzs, 0);
    });
  });

  group('Bid', () {
    test('parses every field the shipper\'s bid card draws', () {
      final bid = Bid.fromJson({
        'id': 'b1',
        'amount_uzs': 2500000,
        'status': 'PENDING',
        'carrier_name': "Sardor Yo'ldoshev",
        'carrier_rating': '5.00',
        'plate_number': '95 G 188 DE',
        'v_type': 'TENT',
        'capacity_kg': 32999,
        'make_model': 'MAN TGX 18.440',
        'message': 'Bugun yuklayman',
        'created_at': '2026-08-10T09:56:00Z',
      });

      expect(bid.amountUzs, 2500000);
      expect(bid.isPending, isTrue);
      expect(bid.carrierRating, 5.0);
      expect(bid.capacityKg, 32999);
      expect(bid.makeModel, 'MAN TGX 18.440');
      expect(bid.createdAt, isNotNull);
    });

    test('an accepted bid is no longer pending', () {
      final bid = Bid.fromJson({'id': 'b2', 'status': 'ACCEPTED'});
      expect(bid.isPending, isFalse);
    });
  });

  group('ApiException.localized', () {
    /// A context carrying real generated localizations for `locale`.
    Future<BuildContext> contextFor(WidgetTester tester, String locale) async {
      late BuildContext captured;
      await tester.pumpWidget(
        Localizations(
          locale: Locale(locale),
          delegates: L.localizationsDelegates,
          child: Builder(
            builder: (context) {
              captured = context;
              return const SizedBox.shrink();
            },
          ),
        ),
      );
      return captured;
    }

    testWidgets('translates the server code instead of echoing its message',
        (tester) async {
      // The API writes its messages in Uzbek. Echoing them put "Kod noto'g'ri"
      // in front of a user reading the app in English.
      const wrongCode =
          ApiException(code: 'OTP_INVALID', message: "Kod noto'g'ri");

      expect(wrongCode.localized(await contextFor(tester, 'en')),
          'The code is incorrect');
      expect(wrongCode.localized(await contextFor(tester, 'ru')), 'Неверный код');
      expect(wrongCode.localized(await contextFor(tester, 'uz')), "Kod noto'g'ri");
    });

    testWidgets('every code the API can return has a translation',
        (tester) async {
      final context = await contextFor(tester, 'en');
      // Kept in step with `grep -rho 'code="[A-Z_]*"' backend/app`. A new
      // server code with no entry here falls back to Uzbek in every language.
      const codes = [
        'OTP_INVALID', 'OTP_NOT_FOUND', 'OTP_ATTEMPTS_EXCEEDED',
        'OTP_RATE_LIMITED', 'NOT_AUTHENTICATED', 'TOKEN_EXPIRED',
        'TOKEN_INVALID', 'TOKEN_WRONG_TYPE', 'NO_REFRESH_TOKEN',
        'ACCOUNT_INACTIVE', 'INSUFFICIENT_ROLE', 'ADMIN_ONLY',
        'LOAD_NOT_FOUND', 'VEHICLE_NOT_FOUND', 'LISTING_NOT_FOUND',
        'TRIP_NOT_FOUND', 'BID_NOT_FOUND', 'DOCUMENT_NOT_FOUND',
        'NOTIFICATION_NOT_FOUND', 'MATCH_NOT_FOUND', 'USER_NOT_FOUND',
        'TRADE_REQUEST_NOT_FOUND', 'NOT_LOAD_OWNER', 'NOT_VEHICLE_OWNER',
        'NOT_LISTING_OWNER', 'NOT_TRIP_PARTICIPANT', 'NOT_DOCUMENT_OWNER',
        'LOAD_NOT_OPEN', 'BID_NOT_PENDING', 'INVALID_TRIP_TRANSITION',
        'REQUEST_NOT_ACTIVE', 'QUOTE_NOT_AVAILABLE', 'DRIVER_NOT_VERIFIED',
        'VEHICLE_NOT_VERIFIED', 'DOCUMENTS_INCOMPLETE', 'ALREADY_SUBMITTED',
        'VERIFICATION_IN_REVIEW', 'DOCUMENT_LOCKED', 'REASON_REQUIRED',
        'BUDGET_RANGE_INVALID', 'CAPACITY_EXCEEDS_VEHICLE', 'WINDOW_IN_PAST',
        'FX_RATE_MISSING', 'STORAGE_UNAVAILABLE', 'STORAGE_NOT_CONFIGURED',
        'TELEGRAM_UNREACHABLE', 'INVALID_PHONE', 'UPLOAD_REJECTED',
      ];

      for (final code in codes) {
        const uzbek = 'server matni';
        final localized =
            ApiException(code: code, message: uzbek).localized(context);
        expect(localized, isNot(uzbek), reason: '$code has no translation');
      }
    });
  });

  group('AppUser roles', () {
    AppUser withRoles(List<String> roles) => AppUser.fromJson({
          'id': 'u1',
          'phone': '+998900000000',
          'full_name': 'Test',
          'roles': roles,
          'locale': 'uz',
          'rating': 5,
          'completed_trips': 0,
          'verification_status': 'APPROVED',
        });

    test('a logistician lands on their own dashboard, not the shipper one', () {
      expect(withRoles(['LOGISTICIAN']).primaryRole, 'LOGISTICIAN');
    });

    test('carrier wins when an account holds several roles', () {
      // A dispatcher who also ships can switch; a driver shown a shipper
      // dashboard is simply lost.
      expect(withRoles(['SHIPPER', 'CARRIER']).primaryRole, 'CARRIER');
    });

    test('brokering is open to the load owner and to any logistician', () {
      // Mirrors the gate in load_detail_screen.dart: a logistician owns no
      // cargo, so an owner-only check hid the matching engine from the one
      // role whose entire job is running it.
      bool canBroker(AppUser user, String shipperId) =>
          user.id == shipperId || user.hasRole('LOGISTICIAN');

      final logistician = withRoles(['LOGISTICIAN']);
      final shipper = withRoles(['SHIPPER']);
      final driver = withRoles(['CARRIER']);

      expect(canBroker(logistician, 'someone-else'), isTrue);
      expect(canBroker(shipper, shipper.id), isTrue);
      expect(canBroker(shipper, 'someone-else'), isFalse);
      expect(canBroker(driver, 'someone-else'), isFalse);
    });
  });

  group('Body type labels', () {
    /// A context carrying real generated localizations for `locale`.
    Future<BuildContext> localised(WidgetTester tester, String locale) async {
      late BuildContext captured;
      await tester.pumpWidget(
        Localizations(
          locale: Locale(locale),
          delegates: L.localizationsDelegates,
          child: Builder(
            builder: (context) {
              captured = context;
              return const SizedBox.shrink();
            },
          ),
        ),
      );
      return captured;
    }

    testWidgets('every body type is translated, distinctly, in all three',
        (tester) async {
      // "Tralk" sat in the Uzbek LOWBOY slot unnoticed: a stray letter in a
      // dropdown item nobody selects is invisible until a driver reads it.
      for (final locale in const ['uz', 'ru', 'en']) {
        final context = await localised(tester, locale);
        final seen = <String, String>{};

        for (final wire in Labels.vehicleTypes) {
          final label = Labels.vehicleType(context, wire);
          expect(label.trim(), isNotEmpty, reason: '$wire in $locale');
          // A duplicate means two body types collapsed onto one label and a
          // filter chip would be ambiguous.
          expect(seen.containsKey(label), isFalse,
              reason: '$wire and ${seen[label]} share "$label" in $locale');
          seen[label] = wire;
        }
      }
    });

    testWidgets('an unknown body type falls back rather than crashing',
        (tester) async {
      final context = await localised(tester, 'uz');
      expect(Labels.vehicleType(context, 'NOT_A_REAL_TYPE'), 'Boshqa');
      expect(Labels.vehicleType(context, null), 'Boshqa');
    });
  });

  group('Profile rows by role', () {
    AppUser withRoles(List<String> roles) => AppUser.fromJson({
          'id': 'u1',
          'phone': '+998900000000',
          'full_name': 'Test',
          'roles': roles,
          'locale': 'uz',
          'rating': 5,
          'completed_trips': 0,
          'verification_status': 'DRAFT',
        });

    test('only a driver is offered verification and a fleet', () {
      // Both rows lead to screens built around a driving licence and a truck.
      // A shipper or a logistician following either one reaches a dead end.
      for (final roles in const [
        ['SHIPPER'],
        ['LOGISTICIAN'],
        ['BUYER'],
      ]) {
        expect(withRoles(roles).hasRole('CARRIER'), isFalse, reason: '$roles');
      }
      expect(withRoles(['CARRIER']).hasRole('CARRIER'), isTrue);
      expect(withRoles(['SHIPPER', 'CARRIER']).hasRole('CARRIER'), isTrue);
    });
  });

  group('Session restore', () {
    /// The rule restore() applies: only a server that refuses the token ends
    /// the session. Anything else and we simply could not ask.
    bool clearsTokens(Object error) =>
        error is! ApiException || error.isUnauthenticated;

    test('a refused token ends the session', () {
      for (final code in const [
        'NOT_AUTHENTICATED',
        'TOKEN_EXPIRED',
      ]) {
        expect(clearsTokens(ApiException(code: code, message: '', statusCode: 401)),
            isTrue,
            reason: code);
      }
    });

    test('an unreachable server keeps it', () {
      // Opening the app in a tunnel used to discard a good token and send the
      // driver back through an OTP to get in again.
      for (final code in const ['NETWORK_ERROR', 'TIMEOUT']) {
        expect(clearsTokens(ApiException(code: code, message: '')), isFalse,
            reason: code);
      }
      expect(
          clearsTokens(
              const ApiException(code: 'INTERNAL_ERROR', message: '', statusCode: 500)),
          isFalse);
    });
  });

  group('Cargo edit prefill', () {
    /// What the detail screen hands the form. A field the parser drops is a
    /// field the form silently blanks, and saving would then erase it.
    final payload = {
      'id': 'l1',
      'title': 'Paxta tolasi',
      'c_type': 'BULK',
      'weight_kg': 18000,
      'volume_m3': 72.0,
      'allowed_v_types': ['TENT', 'BOX'],
      'pickup_city': 'Tashkent',
      'pickup_address': "Sanoat ko'chasi 12",
      'dropoff_city': 'Bukhara',
      'dropoff_address': "Temiryo'l ko'chasi 4",
      'route_km': 581.4,
      'pickup_from': '2026-08-20T06:00:00Z',
      'pickup_until': '2026-08-21T06:00:00Z',
      'deliver_by': '2026-08-23T06:00:00Z',
      'budget_min_uzs': 2000000,
      'budget_max_uzs': 2500000,
      'currency': 'UZS',
      'payment_type': 'BANK_TRANSFER',
      'status': 'OPEN',
      'shipper_id': 's1',
    };

    test('every editable field survives the round trip', () {
      final load = CargoLoad.fromJson(Map<String, dynamic>.from(payload));

      expect(load.title, 'Paxta tolasi');
      expect(load.cargoType, 'BULK');
      expect(load.weightKg, 18000);
      expect(load.volumeM3, 72.0);
      expect(load.allowedVTypes, ['TENT', 'BOX']);
      expect(load.pickupCity, 'Tashkent');
      expect(load.pickupAddress, "Sanoat ko'chasi 12");
      expect(load.dropoffCity, 'Bukhara');
      expect(load.dropoffAddress, "Temiryo'l ko'chasi 4");
      expect(load.pickupFrom, isNotNull);
      expect(load.pickupUntil, isNotNull);
      expect(load.deliverBy, isNotNull);
      expect(load.paymentType, PaymentType.bankTransfer);
      expect(load.currency, 'UZS');
      expect(load.status, 'OPEN');
    });

    test('a USD load prefills the dollars the shipper typed', () {
      final load = CargoLoad.fromJson({
        ...payload,
        'currency': 'USD',
        'fx_rate_to_uzs': 12650.0,
        'budget_min_uzs': 12650000,
        'budget_max_uzs': 15180000,
      });

      // Showing 15 180 000 to someone who entered $1,200 would make the edit
      // form describe a different load from the one they posted.
      expect(load.budgetMinEntered.round(), 1000);
      expect(load.budgetMaxEntered.round(), 1200);
    });

    test('an unknown city is not carried into the picker', () {
      // The coordinates come from the city selection, so a value the app has
      // no entry for cannot be turned back into a point.
      final load = CargoLoad.fromJson({...payload, 'pickup_city': 'Astana'});
      expect(uzCities.containsKey(load.pickupCity), isFalse);
    });
  });

  group('Env', () {
    test('a build with no API_BASE_URL is not configured', () {
      // These tests run with no --dart-define, which is exactly the shape of a
      // release built without the flag. It must not silently resolve to some
      // host someone typed in once.
      expect(Env.isConfigured, isFalse);
      expect(() => Env.apiBaseUrl, throwsStateError);
    });

    test('the error says how to fix it', () {
      // A build-time misconfiguration cannot be corrected at runtime, so the
      // message has to carry the command rather than just the complaint.
      try {
        Env.apiBaseUrl;
        fail('expected a StateError');
      } on StateError catch (error) {
        expect(error.message, contains('API_BASE_URL'));
        expect(error.message, contains('flutter build'));
        expect(error.message, contains('USE_LOCAL_BACKEND'));
      }
    });

    test('no preview host is compiled in', () {
      // The old fallback pointed at whichever Vercel preview was live when it
      // was written; a release without the flag shipped talking to it.
      expect(Env.isConfigured, isFalse,
          reason: 'a default here would make the build silently "work"');
    });
  });
}
