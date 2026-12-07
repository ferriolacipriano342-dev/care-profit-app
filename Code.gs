const SHEET_NAMES = {
  BENEFICIARY: '수급자_관리',
  STAFF: '종사자_관리',
  CLOSING: '월별_마감',
  FORMS: '서식_저장내역'
};

const HEADERS = {
  BENEFICIARY: [
    'ID', '기관명', '기관유형', '기관기호', '시설장성명', '기관전화', '기관주소',
    '수급자성명', '장기요양등급', '이용상태', '입소개시일', '본인부담률',
    '주이용단위', '월이용일수', '외박입원일수', '상급침실료', '등록일시'
  ],
  STAFF: [
    'ID', '기관명', '기관유형', '성명', '직종', '입사일', '근무형태',
    '주근무시간', '기준급여_시급', '연락처', '재직상태', '등록일시'
  ],
  CLOSING: [
    'ID', '기관명', '기관유형', '마감년월', '현원', '총매출', '급여매출',
    '비급여매출', '가산금', '총지출', '인건비', '순수익', '인건비비중', '저장일시'
  ],
  FORMS: [
    'ID', '저장일시', '문서번호', '기관명', '기관유형', '서식종류',
    '대상자_제목', '주요금액요약', '상세JSON'
  ]
};

function getOrCreateSheet(ss, sheetName, headers) {
  let sheet = ss.getSheetByName(sheetName);
  if (!sheet) {
    sheet = ss.insertSheet(sheetName);
    sheet.appendRow(headers);
    sheet.getRange(1, 1, 1, headers.length).setFontWeight('bold').setBackground('#e8eef5');
  } else if (sheet.getLastRow() === 0) {
    sheet.appendRow(headers);
  }
  return sheet;
}

function sheetToObjects(sheet) {
  const data = sheet.getDataRange().getValues();
  if (data.length <= 1) return [];
  const headers = data[0];
  return data.slice(1).map(row => {
    const obj = {};
    headers.forEach((h, i) => {
      obj[h] = row[i];
    });
    return obj;
  });
}

function doGet(e) {
  try {
    const ss = SpreadsheetApp.getActiveSpreadsheet();
    const bSheet = getOrCreateSheet(ss, SHEET_NAMES.BENEFICIARY, HEADERS.BENEFICIARY);
    const sSheet = getOrCreateSheet(ss, SHEET_NAMES.STAFF, HEADERS.STAFF);
    const cSheet = getOrCreateSheet(ss, SHEET_NAMES.CLOSING, HEADERS.CLOSING);
    const fSheet = getOrCreateSheet(ss, SHEET_NAMES.FORMS, HEADERS.FORMS);

    const result = {
      status: 'success',
      beneficiaries: sheetToObjects(bSheet),
      staff: sheetToObjects(sSheet),
      closings: sheetToObjects(cSheet),
      forms: sheetToObjects(fSheet)
    };

    return ContentService
      .createTextOutput(JSON.stringify(result))
      .setMimeType(ContentService.MimeType.JSON);
  } catch (err) {
    return ContentService
      .createTextOutput(JSON.stringify({ status: 'error', message: err.toString() }))
      .setMimeType(ContentService.MimeType.JSON);
  }
}

function upsertRow(sheet, headers, item) {
  const id = item.ID || Utilities.getUuid();
  item.ID = id;
  const now = Utilities.formatDate(new Date(), 'Asia/Seoul', 'yyyy-MM-dd HH:mm:ss');
  if (!item['등록일시']) item['등록일시'] = now;
  if (!item['저장일시']) item['저장일시'] = now;

  const rowValues = headers.map(h => (item[h] !== undefined && item[h] !== null) ? item[h] : '');
  const data = sheet.getDataRange().getValues();

  for (let i = 1; i < data.length; i++) {
    if (String(data[i][0]) === String(id)) {
      sheet.getRange(i + 1, 1, 1, headers.length).setValues([rowValues]);
      return id;
    }
  }
  sheet.appendRow(rowValues);
  return id;
}

function deleteRowById(sheet, id) {
  const data = sheet.getDataRange().getValues();
  for (let i = data.length - 1; i >= 1; i--) {
    if (String(data[i][0]) === String(id)) {
      sheet.deleteRow(i + 1);
      return true;
    }
  }
  return false;
}

function doPost(e) {
  try {
    const payload = JSON.parse(e.postData.contents);
    const action = payload.action;
    const item = payload.data || {};
    const ss = SpreadsheetApp.getActiveSpreadsheet();

    if (action === 'saveBeneficiary') {
      const sheet = getOrCreateSheet(ss, SHEET_NAMES.BENEFICIARY, HEADERS.BENEFICIARY);
      const id = upsertRow(sheet, HEADERS.BENEFICIARY, item);
      return jsonResponse({ status: 'success', id: id });
    }
    if (action === 'deleteBeneficiary') {
      const sheet = getOrCreateSheet(ss, SHEET_NAMES.BENEFICIARY, HEADERS.BENEFICIARY);
      deleteRowById(sheet, payload.id || item.ID);
      return jsonResponse({ status: 'success' });
    }
    if (action === 'saveStaff') {
      const sheet = getOrCreateSheet(ss, SHEET_NAMES.STAFF, HEADERS.STAFF);
      const id = upsertRow(sheet, HEADERS.STAFF, item);
      return jsonResponse({ status: 'success', id: id });
    }
    if (action === 'deleteStaff') {
      const sheet = getOrCreateSheet(ss, SHEET_NAMES.STAFF, HEADERS.STAFF);
      deleteRowById(sheet, payload.id || item.ID);
      return jsonResponse({ status: 'success' });
    }
    if (action === 'saveClosing') {
      const sheet = getOrCreateSheet(ss, SHEET_NAMES.CLOSING, HEADERS.CLOSING);
      const id = upsertRow(sheet, HEADERS.CLOSING, item);
      return jsonResponse({ status: 'success', id: id });
    }
    if (action === 'saveForm') {
      const sheet = getOrCreateSheet(ss, SHEET_NAMES.FORMS, HEADERS.FORMS);
      const id = upsertRow(sheet, HEADERS.FORMS, item);
      return jsonResponse({ status: 'success', id: id });
    }
    if (action === 'deleteForm') {
      const sheet = getOrCreateSheet(ss, SHEET_NAMES.FORMS, HEADERS.FORMS);
      deleteRowById(sheet, payload.id || item.ID);
      return jsonResponse({ status: 'success' });
    }

    return jsonResponse({ status: 'error', message: '알 수 없는 요청: ' + action });
  } catch (err) {
    return jsonResponse({ status: 'error', message: err.toString() });
  }
}

function jsonResponse(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}
