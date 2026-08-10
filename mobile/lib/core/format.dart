import 'package:intl/intl.dart';

/// Display formatting.
///
/// Uzbek sums are large numbers — a two-tonne intercity load is millions — so
/// grouping is not cosmetic, it is the difference between 2 400 000 and
/// 24 00 000 at a glance. Space separators, never a currency symbol: the
/// convention locally is `12 400 000 so'm`.
class Fmt {
  const Fmt._();

  static final _grouped = NumberFormat('#,##0', 'en_US');
  static final _decimal = NumberFormat('#,##0.0', 'en_US');

  /// Narrow no-break space (U+202F) — the separator Uzbek and most of
  /// Europe use, and no-break so `12 400 000` cannot wrap across two lines.
  static const groupSeparator = '\u202F';

  /// Force the separator rather than trusting intl's locale data.
  ///
  /// The en_US pattern has changed what it emits between intl versions — it
  /// used to be a comma and is now U+202F — and a package upgrade silently
  /// altering how every price renders is not something to leave to chance.
  /// A comma would be actively wrong: locally it reads as a decimal point.
  static String _spaced(String value) =>
      value.replaceAll(RegExp('[,\u00A0\u202F ]'), groupSeparator);

  /// Units and magnitude words, per language.
  ///
  /// These were hardcoded Uzbek, so a Russian user saw "3.0 mln" instead of
  /// "3.0 млн" and a distance in "km" rather than "км" — on every cargo and
  /// truck card, in an app whose whole premise is three languages.
  static const _units = {
    'uz': (bn: 'mlrd', mn: 'mln', th: 'ming', som: "so'm", km: 'km', t: 't', kg: 'kg', m3: 'm³'),
    'ru': (bn: 'млрд', mn: 'млн', th: 'тыс.', som: 'сум', km: 'км', t: 'т', kg: 'кг', m3: 'м³'),
    'en': (bn: 'B', mn: 'M', th: 'K', som: "so'm", km: 'km', t: 't', kg: 'kg', m3: 'm³'),
  };

  static ({
    String bn,
    String mn,
    String th,
    String som,
    String km,
    String t,
    String kg,
    String m3,
  }) _u(String locale) => _units[locale] ?? _units['uz']!;

  /// `12 400 000 so'm` — the exact figure, never abbreviated.
  static String uzs(num amount, {String locale = 'uz'}) =>
      '${_spaced(_grouped.format(amount))} ${_u(locale).som}';

  /// A sum in the currency it was entered in, converted for display.
  static String money(num amountUzs,
      {String currency = 'UZS', double rate = 1, String locale = 'uz'}) {
    if (currency == 'UZS' || rate <= 1) return uzs(amountUzs, locale: locale);
    final converted = amountUzs / rate;
    return '\$${_spaced(_decimal.format(converted))}';
  }

  /// Compact form, for cards and tiles where a full sum would wrap.
  ///
  /// Only used where the exact figure is not what the user acts on. Every place
  /// a price is compared or agreed — detail rows, the bid field, the budget
  /// box — uses [uzs], so no amount a user relies on is silently rounded.
  static String uzsShort(num amount, {String locale = 'uz'}) {
    final u = _u(locale);
    if (amount >= 1000000000) {
      return '${(amount / 1000000000).toStringAsFixed(1)} ${u.bn}';
    }
    if (amount >= 1000000) return '${(amount / 1000000).toStringAsFixed(1)} ${u.mn}';
    if (amount >= 1000) return '${(amount / 1000).toStringAsFixed(0)} ${u.th}';
    return _spaced(_grouped.format(amount));
  }

  /// A grouped integer with no unit, for tiles that label the unit
  /// separately.
  static String grouped(num value) => _spaced(_grouped.format(value));

  static String km(num value, {String locale = 'uz'}) =>
      '${_spaced(_grouped.format(value.round()))} ${_u(locale).km}';

  static String kg(num value, {String locale = 'uz'}) {
    final u = _u(locale);
    if (value >= 1000) {
      return '${(value / 1000).toStringAsFixed(value % 1000 == 0 ? 0 : 1)} ${u.t}';
    }
    return '${_spaced(_grouped.format(value))} ${u.kg}';
  }

  static String m3(num value, {String locale = 'uz'}) =>
      '${_decimal.format(value)} ${_u(locale).m3}';

  /// Dates are stored UTC and shown in Asia/Tashkent (UTC+5). The models
  /// already convert to local time on parse, so this only formats.
  static String date(DateTime? when) =>
      when == null ? '—' : DateFormat('dd.MM').format(when);

  static String dateTime(DateTime? when) =>
      when == null ? '—' : DateFormat('dd.MM HH:mm').format(when);

  /// Spelled-out month, so it needs the language: `DateFormat` defaults to
  /// the app's default locale and would print "10 August" in every language.
  static String fullDate(DateTime? when, {String locale = 'uz'}) =>
      when == null ? '—' : DateFormat('dd MMMM, HH:mm', locale).format(when);

  /// "2 soat oldin" style relative time for the notification list, where an
  /// absolute timestamp reads as noise.
  static String relative(DateTime? when, {required String locale}) {
    if (when == null) return '';
    final delta = DateTime.now().difference(when);
    if (delta.inMinutes < 1) {
      return switch (locale) { 'ru' => 'только что', 'en' => 'just now', _ => 'hozir' };
    }
    if (delta.inHours < 1) {
      final m = delta.inMinutes;
      return switch (locale) { 'ru' => '$m мин назад', 'en' => '${m}m ago', _ => '$m daqiqa oldin' };
    }
    if (delta.inDays < 1) {
      final h = delta.inHours;
      return switch (locale) { 'ru' => '$h ч назад', 'en' => '${h}h ago', _ => '$h soat oldin' };
    }
    if (delta.inDays < 7) {
      final d = delta.inDays;
      return switch (locale) { 'ru' => '$d дн назад', 'en' => '${d}d ago', _ => '$d kun oldin' };
    }
    return date(when);
  }
}
