/**
 * The thumbnail frontmatter keeps pointing to the PNG used by social crawlers.
 * Pages display the pre-compressed WebP with the same basename.
 */
export function getDisplayThumbnail(src: string): string {
  return src.startsWith("/thumbnails/")
    ? src.replace(/\.(png|jpe?g)$/i, ".webp")
    : src;
}
