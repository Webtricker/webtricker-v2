import Image from "next/image";
import Link from "next/link";
import whatsAppImg from "@/assets/images/home/whatsapp.png";
import { WHATSAPP_LINK } from "@/lib/constants";

function WhatsAppChat() {
  return (
    <>
      <div className="whatsApp-chat  md:block hidden">
        <Link
          href={WHATSAPP_LINK}
          target="_blank"
          rel="noopener noreferrer"
          aria-label="Chat with Webtricker on WhatsApp"
          onClick={() => {
            // gtag exists only once analytics has loaded; otherwise there is nothing to record.
            (window as any).gtag?.("event", "whatsapp_click");
          }}
        >
          <Image
            width={50}
            height={50}
            src={whatsAppImg.src}
            alt="whatsApp"
          />
        </Link>
      </div>
    </>
  );
}

export default WhatsAppChat;
