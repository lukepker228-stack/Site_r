// Демо-режим статического превью: формы отвечают успехом без сервера
(function () {
  var realFetch = window.fetch;
  window.fetch = function (url) {
    if (typeof url === "string" && url.indexOf("/api/") === 0) {
      var body = url.indexOf("register") !== -1
        ? { ok: true, cabinet_url: "cabinet.html" }
        : { ok: true };
      return Promise.resolve(new Response(JSON.stringify(body), {
        status: 200,
        headers: { "Content-Type": "application/json" }
      }));
    }
    return realFetch.apply(this, arguments);
  };
})();
