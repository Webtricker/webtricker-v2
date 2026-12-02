import { WHATSAPP_LINK } from "@/lib/constants";
import {
  BUSINESS_HOURS,
  PLAN_GROUPS,
  PRICING_FAQS,
  PRICING_PLANS,
  REGION_NOTE,
  STARTING_PRICE_NOTE,
  formatPrice,
  type PricingPlan,
} from "@/lib/pricing";
import { PageHead } from "../parts";
import { Roll } from "../ui";

const WhatsAppButton = ({ label, plan, solid }: { label: string; plan?: string; solid?: boolean }) => (
  <a
    className={`pill${solid ? " pill--solid" : ""}`}
    href={WHATSAPP_LINK}
    target="_blank"
    rel="noopener noreferrer"
    // Starts with the visible text, then says which plan and where it goes.
    aria-label={`${label}${plan ? ` for ${plan}` : ""} (opens WhatsApp in a new tab)`}
  >
    <Roll>{label}</Roll>
  </a>
);

const PlanCard = ({ plan }: { plan: PricingPlan }) => (
  <li className={`plan${plan.featured ? " plan--featured" : ""}`} id={plan.id}>
    <h3>{plan.name}</h3>
    <p className="plan__desc">{plan.description}</p>
    <p className="plan__price">
      {plan.price === null ? (
        <b>Custom quote</b>
      ) : (
        <>
          {plan.priceType === "from" ? <span className="mono">Starting at</span> : null}
          <b>{formatPrice(plan.price, plan.currency)}</b>
          {plan.unitLabel ? <span className="mono">{plan.unitLabel}</span> : null}
        </>
      )}
    </p>
    <WhatsAppButton label={plan.ctaLabel} plan={plan.name} />
  </li>
);

export default function PricingStudio() {
  return (
    <main className="page" data-page="pricing">
      <PageHead
        video="pricing"
        crumb="Pricing"
        title="Pricing"
        lead="Transparent pricing, built for growth: websites, stores, web apps and care plans."
        cta={{ href: "/free-consultation", label: "Get a Custom Quote" }}
      />
      <section className="chapter" style={{ paddingTop: 0 }}>
        <div className="wrap">
          <div className="plan-notes">
            <p>{STARTING_PRICE_NOTE}</p>
            <p>{REGION_NOTE}</p>
          </div>
          {PLAN_GROUPS.map((group) => (
            <section className="plan-group" key={group.id} aria-labelledby={`plans-${group.id}`}>
              <div className="eyebrow">
                <h2 id={`plans-${group.id}`}>{group.name}</h2>
                <span className="mono mute">{group.billing}</span>
              </div>
              <ul className="plans">
                {PRICING_PLANS.filter((p) => p.group === group.id).map((p) => (
                  <PlanCard plan={p} key={p.id} />
                ))}
              </ul>
            </section>
          ))}
        </div>
      </section>
      <section className="chapter" style={{ paddingTop: 0 }} aria-labelledby="pricing-faq">
        <div className="wrap">
          <div className="eyebrow">
            <h2 id="pricing-faq">Frequently asked questions</h2>
          </div>
          <div className="cfaq">
            {PRICING_FAQS.map((f) => (
              <div key={f.q} className="cfaq__item">
                <h3>{f.q}</h3>
                <p>{f.a}</p>
              </div>
            ))}
          </div>
          <div className="plan-end">
            <p className="mono mute">{BUSINESS_HOURS}</p>
            <WhatsAppButton label="Get a quote on WhatsApp" solid />
          </div>
        </div>
      </section>
    </main>
  );
}
