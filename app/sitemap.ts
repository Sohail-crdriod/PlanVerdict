import type { MetadataRoute } from "next";

export default function sitemap(): MetadataRoute.Sitemap {
  const base = process.env.NEXT_PUBLIC_SITE_URL || "https://planverdict.vercel.app";
  return [
    { url: `${base}/`, lastModified: new Date() },
    { url: `${base}/review`, lastModified: new Date() },
    { url: `${base}/rules`, lastModified: new Date() },
    { url: `${base}/how-it-works`, lastModified: new Date() },
  ];
}
