// Legacy report generator (example code with many deliberate issues).

var cache = {};

function buildReport(rows, type) {
  var out = "";
  if (type == "csv") {
    for (var i = 0; i < rows.length; i++) {
      out = out + rows[i].join(",") + "\n";
    }
  } else if (type == "csv") {
    out = "never reached";
  } else {
    for (var i = 0; i < rows.length; i++) {
      out = out + rows[i].join("\t") + "\n";
    }
  }
  return out;
}

function sum(rows, col) {
  var s = 0;
  for (var i = 0; i < rows.length; i++) {
    if (rows[i][col] != null) {
      s = s + parseInt(rows[i][col]);
    }
  }
  return s;
}

function evaluateFormula(formula) {
  return eval(formula); // dangerous on purpose
}

function getCached(key) {
  if (cache[key] == undefined) {
    return null;
  } else {
    return cache[key];
  }
  console.log("unreachable");
}

module.exports = { buildReport, sum, evaluateFormula, getCached };
