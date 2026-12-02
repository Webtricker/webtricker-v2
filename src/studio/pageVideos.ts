/** Pages whose hero plays a looping background video from public/videos/pages/<slug>.mp4 (+ <slug>.webp poster). */
export const PAGE_VIDEOS: string[] = ["about", "services", "portfolio", "blog", "training", "career", "contact", "consult", "pricing"];

/** Pages that also have a portrait cut (<slug>-portrait.mp4), played on portrait screens. */
export const PORTRAIT_VIDEOS: string[] = ["pricing"];

/** Bump when a page's video files are replaced, so browsers holding the cached old file fetch the new one. */
export const VIDEO_VERSIONS: Record<string, number> = { pricing: 2 };
