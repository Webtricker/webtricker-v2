import type { Metadata } from "next";
import PricingStudio from "@/studio/pages/PricingStudio";
import { BRAND } from "@/studio/brand";
import { PLAN_GROUPS, PRICING_FAQS, PRICING_PLANS, type PricingPlan } from "@/lib/pricing";

const URL = "https://webtricker.com/pricing";
const TITLE = "Website Development Pricing in BDT"; // the layout appends " | Webtricker"
const SHARE_TITLE = `${TITLE} | Webtricker`;
const DESCRIPTION =
  "BDT pricing for WordPress, Shopify, Laravel, Webflow, web app and monthly care plans. Get a quote on WhatsApp.";
const IMAGE = { url: "/opengraph-image.png", width: 1200, height: 630, alt: "Webtricker pricing" };

export function generateMetadata(): Metadata {
  return {
    title: TITLE,
    description: DESCRIPTION,
    alternates: { canonical: URL },
    openGraph: {
      type: "website",
      url: URL,
      siteName: "Webtricker",
      title: SHARE_TITLE,
      description: DESCRIPTION,
      images: [IMAGE],
      locale: "en_US",
    },
    twitter: {
      card: "summary_large_image",
      site: "@webtricker",
      title: SHARE_TITLE,
      description: DESCRIPTION,
      images: [IMAGE.url],
    },
  };
}

const offer = (p: PricingPlan) => {
  const base = {
    "@type": "Offer",
    name: p.name,
    description: p.description,
    url: `${URL}#${p.id}`,
    itemOffered: { "@type": "Service", name: p.name },
  };
  if (p.price === null) return base;
  if (p.priceType === "from") {
    return {
      ...base,
      priceCurrency: p.currency,
      priceSpecification: { "@type": "PriceSpecification", priceCurrency: p.currency, minPrice: p.price },
    };
  }
  return {
    ...base,
    priceCurrency: p.currency,
    price: p.price,
    ...(p.priceType === "monthly"
      ? {
          priceSpecification: {
            "@type": "UnitPriceSpecification",
            priceCurrency: p.currency,
            price: p.price,
            unitText: "MONTH",
          },
        }
      : {}),
  };
};

const serviceSchema = {
  "@context": "https://schema.org",
  "@type": "Service",
  "@id": `${URL}#services`,
  name: "Webtricker website development and care services",
  url: URL,
  provider: { "@type": "Organization", "@id": BRAND.orgId, name: BRAND.legalName, url: "https://webtricker.com" },
  areaServed: { "@type": "Country", name: "Bangladesh" },
  hasOfferCatalog: {
    "@type": "OfferCatalog",
    name: "Pricing",
    itemListElement: PLAN_GROUPS.map((g) => ({
      "@type": "OfferCatalog",
      name: g.name,
      itemListElement: PRICING_PLANS.filter((p) => p.group === g.id).map(offer),
    })),
  },
};

const faqSchema = {
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "@id": `${URL}#faq`,
  mainEntity: PRICING_FAQS.map((f) => ({
    "@type": "Question",
    name: f.q,
    acceptedAnswer: { "@type": "Answer", text: f.a },
  })),
};

export default function PricingPage() {
  return (
    <>
      {[serviceSchema, faqSchema].map((schema) => (
        <script
          key={schema["@id"]}
          type="application/ld+json"
          // "<" is escaped so no string in the data can close the script tag
          dangerouslySetInnerHTML={{ __html: JSON.stringify(schema).replace(/</g, "\\u003c") }}
        />
      ))}
      <PricingStudio />
    </>
  );
}
