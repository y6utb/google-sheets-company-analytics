/**
 * Автоотчёт «Офис-Профи»: собирает сводку из расчётных листов
 * и отправляет HTML-письмо на почту владельца таблицы.
 *
 * Установка: Расширения → Apps Script → вставить код → выполнить sendReport.
 * Автоматизация: Триггеры → sendReport → по времени (например, 1-го числа месяца).
 */

const SS = SpreadsheetApp.getActiveSpreadsheet();

// Пункт меню в самой таблице: 📊 Отчёты → Отправить сводку
function onOpen() {
  SpreadsheetApp.getUi().createMenu('📊 Отчёты')
    .addItem('Отправить сводку на почту', 'sendReport')
    .addToUi();
}

function sendReport() {
  const fmtMln = v => (v / 1e6).toFixed(1).replace('.', ',') + ' млн ₽';
  const fmtPct = v => (v * 100).toFixed(0) + '%';

  // Продажи: последний месяц из блока план-факт
  const rs = SS.getSheetByName('Расчёты_продажи');
  const pf = rs.getRange('A2:D25').getValues().filter(r => r[0]);
  const [mon, plan, fact, ratio] = pf[pf.length - 1];
  // формат в часовом поясе таблицы, иначе полночь 1-го числа может «уехать» в прошлый месяц
  const monStr = Utilities.formatDate(new Date(mon), SS.getSpreadsheetTimeZone(), 'MM.yyyy');

  // Выставляем месяц в интерактивную таблицу менеджеров и читаем её
  rs.getRange('I1').setValue(mon);
  SpreadsheetApp.flush();
  const mgrs = rs.getRange('H4:L30').getValues().filter(r => r[0]);
  const byFact = [...mgrs].sort((a, b) => b[3] - a[3]);
  const byRatio = [...mgrs].sort((a, b) => a[4] - b[4]);
  const top = byFact[0], anti = byRatio[0];

  // Маркетинг: каналы, не окупающие маржу
  const rm = SS.getSheetByName('Расчёты_маркетинг');
  const bad = rm.getRange('A2:I6').getValues().filter(r => r[8] < 1).map(r => r[0]);

  // HR: последний месяц динамики
  const rh = SS.getSheetByName('Расчёты_HR');
  const hr = rh.getRange('E2:H25').getValues().filter(r => r[0]);
  const [, hired, fired, headcount] = hr[hr.length - 1];

  const html = `
    <h2>Офис-Профи: сводка за ${monStr}</h2>
    <ul>
      <li>Выручка: <b>${fmtMln(fact)}</b> — план ${fmtMln(plan)}, выполнение <b>${fmtPct(ratio)}</b></li>
      <li>Лучший менеджер: <b>${top[2]}</b> — ${fmtMln(top[3])} (${fmtPct(top[4])} плана)</li>
      <li>Требует внимания: ${anti[2]} — ${fmtPct(anti[4])} плана</li>
      <li>Каналы с ROMI ниже окупаемости: <b style="color:#c00">${bad.join(', ') || 'нет 🎉'}</b></li>
      <li>Штат: ${headcount} чел. (за месяц наняты ${hired}, ушли ${fired})</li>
    </ul>
    <p>Сформировано автоматически из <a href="${SS.getUrl()}">Google Sheets</a>.</p>`;

  MailApp.sendEmail({
    to: Session.getActiveUser().getEmail(),
    subject: 'Офис-Профи: сводка за ' + monStr,
    htmlBody: html,
  });
}
