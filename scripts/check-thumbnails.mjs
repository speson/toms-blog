import fs from "node:fs";
import path from "node:path";

const dir = path.join(process.cwd(), "public", "thumbnails");
const missing = fs
  .readdirSync(dir)
  .filter((name) => /\.(png|jpe?g)$/i.test(name))
  .map((name) => name.replace(/\.(png|jpe?g)$/i, ".webp"))
  .filter((name) => !fs.existsSync(path.join(dir, name)));

if (missing.length > 0) {
  console.error(
    "Missing display thumbnails:\n" +
      missing.map((name) => "  public/thumbnails/" + name).join("\n") +
      "\nRun: python3 scripts/convert-thumbnails.py <slug>"
  );
  process.exit(1);
}
