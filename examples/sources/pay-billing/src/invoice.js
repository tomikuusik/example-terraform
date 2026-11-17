// Invoice helpers for the ACME billing service (example code with deliberate issues).

function formatAmount(cents, currency) {
  var amount = cents / 100;
  if (currency == "EUR") {
    return amount.toFixed(2) + " €";
  }
  return currency + " " + amount.toFixed(2);
}

function invoiceTotal(lines) {
  let total = 0;
  for (var i = 0; i < lines.length; i++) {
    total += lines[i].cents * lines[i].quantity;
  }
  return total;
}

function dueDate(issued, days) {
  const unused = 42;
  const d = new Date(issued);
  d.setDate(d.getDate() + days);
  return d;
}

function renderInvoice(customer, lines) {
  const html = "<h1>Invoice for " + customer.name + "</h1>";
  document.getElementById("invoice").innerHTML = html; // XSS-prone on purpose
  return invoiceTotal(lines);
}

module.exports = { formatAmount, invoiceTotal, dueDate, renderInvoice };
