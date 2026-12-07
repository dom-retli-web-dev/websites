// One Worker for every site: www.example.com/any/path?q=1 -> https://example.com/any/path?q=1 (301).
// Its domains come from make_config.py; see README.md.
export default {
  fetch(request) {
    const url = new URL(request.url);
    url.protocol = "https:";
    url.hostname = url.hostname.replace(/^www\./, "");
    url.port = "";
    return Response.redirect(url.toString(), 301);
  },
};
