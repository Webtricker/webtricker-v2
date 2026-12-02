/**
 * The single source of truth for the /pricing page: every plan, price and line of pricing copy.
 * The same plans and prices are listed in the WhatsApp Business catalog; change both together.
 *
 * TODO(facts needed): none of the following is shown on the page until supplied.
 *  - What each plan includes (feature list per plan).
 *  - Delivery time per plan.
 *  - Revision rounds.
 *  - Payment terms (advance, milestones, billing date for monthly plans).
 *  - Refund and cancellation terms; minimum term for monthly plans.
 *  - Support, uptime or warranty commitments.
 *  - Whether prices include VAT/tax, domain, hosting, themes or app subscriptions.
 *  - Which plan, if any, should be highlighted (`featured`).
 *
 * TODO(catalog): add "laravel-development", "webflow-framer", "speed-optimisation" and "marketing-care"
 * (prices approved for publishing on 2026-11-30) to the WhatsApp Business catalog.
 */

export type PriceType = "from" | "fixed" | "monthly" | "custom";
export type PlanGroupId = "build" | "upgrade" | "care";

export interface PricingPlan {
  id: string;
  name: string;
  group: PlanGroupId;
  /** null when no price is published (custom quote). */
  price: number | null;
  priceType: PriceType;
  currency: string;
  unitLabel: string;
  description: string;
  /** Not used yet: the WhatsApp short link carries its own fixed message. */
  waMessage: string;
  ctaLabel: string;
  featured: boolean;
}

export const CURRENCY = "BDT";

export const PLAN_GROUPS: { id: PlanGroupId; name: string; billing: string }[] = [
  { id: "build", name: "Build", billing: "One-time" },
  { id: "upgrade", name: "Fix and Upgrade", billing: "One-time" },
  { id: "care", name: "Monthly Care", billing: "Recurring" },
];

const UNIT: Record<PriceType, string> = {
  from: "one-time",
  fixed: "one-time",
  monthly: "/ month",
  custom: "",
};

const plan = (
  id: string,
  group: PlanGroupId,
  name: string,
  priceType: PriceType,
  price: number | null,
  description: string,
): PricingPlan => ({
  id,
  name,
  group,
  price,
  priceType,
  currency: CURRENCY,
  unitLabel: UNIT[priceType],
  description,
  waMessage: `Hi Webtricker, I'd like a quote for ${name}.`,
  ctaLabel: priceType === "custom" ? "Request a custom quote" : "Get a quote",
  featured: false,
});

export const PRICING_PLANS: PricingPlan[] = [
  plan("wordpress-development", "build", "WordPress Web Development", "from", 25000, "A website built on WordPress."),
  plan("woocommerce-store", "build", "WooCommerce Store Development", "from", 30000, "An online store built with WooCommerce."),
  plan("shopify-development", "build", "Shopify Website Development", "from", 35000, "A website built on Shopify."),
  plan("custom-website", "build", "Custom Website Build", "from", 45000, "A website built to your own requirements."),
  plan("laravel-development", "build", "Laravel Web Development", "from", 45000, "A website or web application built on Laravel."),
  plan("webflow-framer", "build", "Webflow and Framer Motion Website", "from", 35000, "A website built in Webflow, with motion powered by Framer Motion."),
  plan("web-application", "build", "Web Application Development", "from", 70000, "A web application built to your requirements."),
  plan("enterprise", "build", "Enterprise Builds", "custom", null, "Enterprise-level builds, quoted to your requirements."),

  plan("ai-site-reskin", "upgrade", "AI-Built Website Reskin and Polish", "from", 20000, "A new look and polish for a website built with AI tools."),
  plan("store-migration", "upgrade", "Store Migration to Shopify or WooCommerce", "from", 25000, "Move your online store to Shopify or WooCommerce."),
  plan("seo-aeo-geo-audit", "upgrade", "Technical SEO + AEO/GEO Audit Sprint", "from", 15000, "An audit of technical SEO, answer engine and generative engine optimisation."),
  plan("speed-optimisation", "upgrade", "Website Speed Optimisation", "from", 12000, "Make an existing website load faster and improve Core Web Vitals."),

  plan("essential-care", "care", "Essential Care Plan", "monthly", 25000, "Monthly care for your website."),
  plan("store-care", "care", "E-commerce Store Care", "monthly", 20000, "Monthly care for your online store."),
  plan("marketing-care", "care", "SEO and Digital Marketing Care", "monthly", 30000, "Monthly SEO and digital marketing for your business."),
  plan("agency-retainer", "care", "Agency Retainer", "monthly", 60000, "A monthly retainer for agency work."),
];

export const formatPrice = (amount: number, currency: string = CURRENCY) =>
  `${currency} ${amount.toLocaleString("en-US")}`;

export const BUSINESS_HOURS = "Sunday to Thursday, 10 AM to 7 PM Dhaka time (UTC+6).";
export const STARTING_PRICE_NOTE = `Prices are starting prices in ${CURRENCY}. Final quote is confirmed after we review your requirements.`;
export const REGION_NOTE =
  "Pricing shown is for Bangladesh clients. International projects are quoted separately.";

export const PRICING_FAQS: { q: string; a: string }[] = [
  {
    q: "What does “Starting at” mean?",
    a: `It is the starting price in ${CURRENCY}. The final quote is confirmed after we review your requirements.`,
  },
  {
    q: "How do I get a quote?",
    a: "Message us on WhatsApp using any quote button on this page.",
  },
  { q: "What are your business hours?", a: BUSINESS_HOURS },
  { q: "Do these prices apply outside Bangladesh?", a: REGION_NOTE },
  {
    q: "What does “custom quote” mean?",
    a: "No price is published for that plan. The quote is confirmed after we review your requirements.",
  },
];
