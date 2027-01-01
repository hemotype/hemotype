document.getElementById("route").textContent = "Route: " + location.pathname;
fetch("/files").then(function (r) { return r.json(); }).then(function (items) {
  var list = document.getElementById("files");
  items.forEach(function (f) {
    var li = document.createElement("li");
    var a = document.createElement("a");
    a.href = f.url;
    a.textContent = f.name;
    li.appendChild(a);
    list.appendChild(li);
  });
});
