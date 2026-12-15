// Run by `npm run build:bootstrap` on static/css/bootstrap.css only.
// Bootstrap 6's Sass emits unprefixed custom properties; shadcn-bootstrap's bridge expects `--bs-*`.
// Never run this over shadcn-bootstrap's own CSS: prefixing its tokens breaks every component.
import prefixCustomProperties from "postcss-prefix-custom-properties";

export default {
  plugins: [prefixCustomProperties({ prefix: "bs-", ignore: [/^--bs-/] })],
};
