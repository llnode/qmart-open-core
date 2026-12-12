/**
 * Typo-compatibility alias (`/pricavy`) permanently redirecting to the canonical
 * Qmart Open Core privacy policy at `/open-core/privacy`.
 */
import { permanentRedirect } from "next/navigation";

export default function OpenCorePricavyRedirectPage() {
  permanentRedirect("/open-core/privacy");
}
