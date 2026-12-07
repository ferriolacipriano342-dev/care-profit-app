/**
 * 장기요양 기관 수익·인력 통합 관리 - Google Apps Script 웹 앱
 * 대상 스프레드시트: 11tBL3yHyQNLb0A32Saiv1TpjIwzpasZEjIpuc6FgOB4
 *
 * 사용법
 * 1) 스프레드시트 > 확장 프로그램 > Apps Script 에 이 코드 전체를 붙여넣고 저장
 * 2) (최초 1회) 함수 목록에서 setupSheets 선택 후 [실행] -> 권한 승인
 *    (6개 탭과 헤더, 기준정보 기본값이 없을 때만 자동 생성됩니다)
 * 3) 배포 > 새 배포 > 유형: 웹 앱
 *    - 다음 사용자로 실행: 나
 *    - 액세스 권한이 있는 사용자: 모든 사용자
 * 4) 발급된 웹 앱 URL(.../exec)을 Streamlit Secrets 의 APPS_SCRIPT_URL 에 입력
 *
 * API
 *  GET  ?action=all                 -> { "시트명": [ {헤더: 값, ...}, ... ], ... }
 *  GET  ?action=sheet&sheet=시트명   -> [ {...}, ... ]
 *  POST {"action":"append","sheet":"수급자","row":{...}}
 *  POST {"action":"upsert","sheet":"월별마감","keys":["close_ym","facility_type"],"row":{...}}
 *  POST {"action":"update","sheet":"수급자","keys":["client_id"],"row":{...}}   (일치하는 행만 수정)
 *  POST {"action":"delete","sheet":"서식_저장내역","keys":["문서번호"],"row":{"문서번호":"..."}}
 */

var SPREADSHEET_ID = '11tBL3yHyQNLb0A32Saiv1TpjIwzpasZEjIpuc6FgOB4';

var SHEET_HEADERS = {
  '기준정보_수가': ['year', 'facility_type', 'grade', 'service_unit', 'unit_fee', 'nhis_rate', 'meal_fee', 'snack_fee'],
  '기준정보_요율': ['item_key', 'value'],
  '수급자': ['client_id', 'facility_type', 'name', 'grade', 'copay_rate', 'status', 'start_date', 'end_date', 'monthly_days', 'overnight_days', 'service_unit', 'room_extra_fee'],
  '종사자': ['staff_id', 'facility_type', 'name', 'role', 'emp_type', 'status', 'hire_date', 'work_hours', 'base_salary', 'fixed_allowance', 'night_shifts'],
  '고정비': ['cost_id', 'facility_type', 'category', 'item_name', 'cost_type', 'amount', 'payment_day', 'note'],
  '월별마감': ['close_ym', 'facility_type', 'client_cnt', 'total_revenue', 'care_revenue', 'non_covered_revenue', 'bonus_revenue', 'penalty_amount', 'labor_cost', 'fixed_cost', 'var_cost', 'total_expense', 'net_profit', 'labor_ratio', 'saved_at', 'memo'],
  '서식_저장내역': ['저장일시', '문서번호', '기관유형', '서식종류', '대상자/제목', '주요금액요약', '상세JSON데이터']
};

// 날짜로 자동 변환되면 안 되는 문자열 컬럼
var TEXT_COLUMNS = ['close_ym', 'start_date', 'end_date', 'hire_date', 'saved_at', 'client_id', 'staff_id', 'cost_id', '저장일시', '문서번호'];

function getSS_() {
  var active = SpreadsheetApp.getActiveSpreadsheet();
  return active ? active : SpreadsheetApp.openById(SPREADSHEET_ID);
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

function cellToValue_(v, header) {
  if (v instanceof Date) {
    var tz = Session.getScriptTimeZone();
    if (header === 'close_ym') return Utilities.formatDate(v, tz, 'yyyy-MM');
    if (header === 'saved_at') return Utilities.formatDate(v, tz, 'yyyy-MM-dd HH:mm');
    return Utilities.formatDate(v, tz, 'yyyy-MM-dd');
  }
  return v;
}

function readRows_(sheet) {
  var values = sheet.getDataRange().getValues();
  if (values.length < 2) return [];
  var headers = values[0].map(function (h) { return String(h).trim(); });
  var rows = [];
  for (var i = 1; i < values.length; i++) {
    var empty = values[i].every(function (c) { return c === '' || c === null; });
    if (empty) continue;
    var obj = {};
    for (var j = 0; j < headers.length; j++) {
      if (headers[j] === '') continue;
      obj[headers[j]] = cellToValue_(values[i][j], headers[j]);
    }
    rows.push(obj);
  }
  return rows;
}

function getSheet_(name) {
  var ss = getSS_();
  var sheet = ss.getSheetByName(name);
  if (!sheet && SHEET_HEADERS.hasOwnProperty(name)) {
    sheet = ss.insertSheet(name);
    var h = SHEET_HEADERS[name];
    sheet.getRange(1, 1, 1, h.length).setValues([h]);
    sheet.setFrozenRows(1);
  }
  if (!sheet) throw new Error('시트를 찾을 수 없습니다: ' + name);
  return sheet;
}

function ensureHeaders_(sheet, row) {
  var lastCol = sheet.getLastColumn();
  var headers = lastCol > 0 ? sheet.getRange(1, 1, 1, lastCol).getValues()[0].map(function (h) { return String(h).trim(); }) : [];
  if (headers.length === 0 || headers.every(function (h) { return h === ''; })) {
    headers = SHEET_HEADERS[sheet.getName()] || Object.keys(row);
    sheet.getRange(1, 1, 1, headers.length).setValues([headers]);
  }
  Object.keys(row).forEach(function (k) {
    if (headers.indexOf(k) === -1) {
      headers.push(k);
      sheet.getRange(1, headers.length).setValue(k);
    }
  });
  return headers;
}

function rowToArray_(headers, row) {
  return headers.map(function (h) { return row.hasOwnProperty(h) ? row[h] : ''; });
}

function applyTextFormat_(sheet, headers, rowIndex) {
  headers.forEach(function (h, idx) {
    if (TEXT_COLUMNS.indexOf(h) !== -1) {
      sheet.getRange(rowIndex, idx + 1).setNumberFormat('@');
    }
  });
}

function findRowIndex_(sheet, headers, keys, row) {
  var values = sheet.getDataRange().getValues();
  for (var i = 1; i < values.length; i++) {
    var match = keys.every(function (k) {
      var col = headers.indexOf(k);
      if (col === -1) return false;
      return String(cellToValue_(values[i][col], k)).trim() === String(row[k]).trim();
    });
    if (match) return i + 1; // 1-based
  }
  return -1;
}

function doGet(e) {
  try {
    var action = (e && e.parameter && e.parameter.action) || 'all';
    if (action === 'all') {
      var result = {};
      Object.keys(SHEET_HEADERS).forEach(function (name) {
        var sheet = getSS_().getSheetByName(name);
        result[name] = sheet ? readRows_(sheet) : [];
      });
      return json_(result);
    }
    if (action === 'sheet') {
      return json_(readRows_(getSheet_(e.parameter.sheet)));
    }
    return json_({ ok: true, message: 'care-profit-app Apps Script is running', sheets: Object.keys(SHEET_HEADERS) });
  } catch (err) {
    return json_({ error: String(err) });
  }
}

function doPost(e) {
  var lock = LockService.getScriptLock();
  try {
    lock.waitLock(20000);
    var body = JSON.parse(e.postData.contents);
    var action = body.action;
    var sheet = getSheet_(body.sheet);
    var row = body.row || {};
    var headers = ensureHeaders_(sheet, row);

    if (action === 'append') {
      var newIndex = sheet.getLastRow() + 1;
      applyTextFormat_(sheet, headers, newIndex);
      sheet.getRange(newIndex, 1, 1, headers.length).setValues([rowToArray_(headers, row)]);
      return json_({ ok: true, action: 'append', row: newIndex });
    }

    if (action === 'upsert' || action === 'update') {
      var keys = body.keys || [];
      if (keys.length === 0) throw new Error('keys 가 필요합니다.');
      var idx = findRowIndex_(sheet, headers, keys, row);
      if (idx === -1) {
        if (action === 'update') throw new Error('수정할 행을 찾지 못했습니다.');
        idx = sheet.getLastRow() + 1;
      }
      applyTextFormat_(sheet, headers, idx);
      sheet.getRange(idx, 1, 1, headers.length).setValues([rowToArray_(headers, row)]);
      return json_({ ok: true, action: action, row: idx });
    }

    if (action === 'delete') {
      var delKeys = body.keys || [];
      if (delKeys.length === 0) throw new Error('keys 가 필요합니다.');
      var delIdx = findRowIndex_(sheet, headers, delKeys, row);
      if (delIdx === -1) throw new Error('삭제할 행을 찾지 못했습니다.');
      sheet.deleteRow(delIdx);
      return json_({ ok: true, action: 'delete', row: delIdx });
    }

    throw new Error('알 수 없는 action: ' + action);
  } catch (err) {
    return json_({ ok: false, error: String(err) });
  } finally {
    try { lock.releaseLock(); } catch (x) {}
  }
}

/** 최초 1회 실행: 6개 탭/헤더 생성 + 기준정보 기본값 입력(비어 있을 때만) */
function setupSheets() {
  var ss = getSS_();
  Object.keys(SHEET_HEADERS).forEach(function (name) {
    var sheet = ss.getSheetByName(name) || ss.insertSheet(name);
    if (sheet.getLastRow() === 0) {
      var h = SHEET_HEADERS[name];
      sheet.getRange(1, 1, 1, h.length).setValues([h]);
      sheet.setFrozenRows(1);
    }
  });

  var fees = ss.getSheetByName('기준정보_수가');
  if (fees.getLastRow() < 2) {
    var feeRows = [
      [2026, '노인요양공동생활가정', '1등급', '1일', 88000, 0.80, 12000, 3000],
      [2026, '노인요양공동생활가정', '2등급', '1일', 81500, 0.80, 12000, 3000],
      [2026, '노인요양공동생활가정', '3등급', '1일', 75500, 0.80, 12000, 3000],
      [2026, '노인요양공동생활가정', '4등급', '1일', 75500, 0.80, 12000, 3000],
      [2026, '요양원', '1등급', '1일', 91000, 0.80, 12000, 3000],
      [2026, '요양원', '2등급', '1일', 84500, 0.80, 12000, 3000],
      [2026, '요양원', '3등급', '1일', 78500, 0.80, 12000, 3000],
      [2026, '요양원', '4등급', '1일', 78500, 0.80, 12000, 3000],
      [2026, '주간보호', '1등급', '8~10시간', 68000, 0.85, 5000, 2000],
      [2026, '주간보호', '2등급', '8~10시간', 63000, 0.85, 5000, 2000],
      [2026, '주간보호', '3등급', '8~10시간', 58000, 0.85, 5000, 2000],
      [2026, '주간보호', '4등급', '8~10시간', 55000, 0.85, 5000, 2000],
      [2026, '방문요양', '1등급', '180분', 64000, 0.85, 0, 0],
      [2026, '방문요양', '2등급', '180분', 64000, 0.85, 0, 0],
      [2026, '방문요양', '3등급', '180분', 64000, 0.85, 0, 0],
      [2026, '방문요양', '4등급', '180분', 64000, 0.85, 0, 0]
    ];
    fees.getRange(2, 1, feeRows.length, feeRows[0].length).setValues(feeRows);
  }

  var rates = ss.getSheetByName('기준정보_요율');
  if (rates.getLastRow() < 2) {
    var rateRows = [
      ['employer_ins_rate', 0.105],
      ['severance_rate', 0.0833],
      ['night_rate', 1.5],
      ['hourly_caregiver_ratio', 0.75]
    ];
    rates.getRange(2, 1, rateRows.length, 2).setValues(rateRows);
  }

  // 날짜/ID 컬럼은 문자열로 고정
  Object.keys(SHEET_HEADERS).forEach(function (name) {
    var sheet = ss.getSheetByName(name);
    var h = SHEET_HEADERS[name];
    h.forEach(function (col, i) {
      if (TEXT_COLUMNS.indexOf(col) !== -1) {
        sheet.getRange(2, i + 1, Math.max(sheet.getMaxRows() - 1, 1), 1).setNumberFormat('@');
      }
    });
  });
}
