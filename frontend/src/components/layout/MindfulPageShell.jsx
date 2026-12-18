import avocadoImg from "../../assets/home/avocado.png";
import grapesImg from "../../assets/home/grapes.png";
import orangeImg from "../../assets/home/orange.png";

export function SparkleAccent({ className = "" }) {
  return (
    <svg
      className={`mindful-doodle ${className}`}
      viewBox="0 0 64 64"
      fill="none"
      aria-hidden="true"
    >
      <path
        d="M28 10L30.8 18.2L39 21L30.8 23.8L28 32L25.2 23.8L17 21L25.2 18.2L28 10Z"
        fill="#3b8d2c"
      />
      <path
        d="M46 31L47.7 36.3L53 38L47.7 39.7L46 45L44.3 39.7L39 38L44.3 36.3L46 31Z"
        fill="#5aa844"
      />
    </svg>
  );
}

export function MotionLines({ className = "" }) {
  return (
    <svg
      className={`mindful-motion ${className}`}
      viewBox="0 0 46 36"
      fill="none"
      aria-hidden="true"
    >
      <path d="M8 24C18 26 29 22 38 14" stroke="#4f993c" strokeWidth="1.8" strokeLinecap="round" />
      <path d="M14 31C23 32 32 28 40 22" stroke="#6bb456" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

export function OliveBranchIllustration({ className = "" }) {
  return (
    <svg
      className={`mindful-branch ${className}`}
      viewBox="0 0 300 220"
      fill="none"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="nwLeafDark" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#3c7a34" />
          <stop offset="100%" stopColor="#1e4620" />
        </linearGradient>
        <linearGradient id="nwLeafFresh" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#65a844" />
          <stop offset="100%" stopColor="#2e6b29" />
        </linearGradient>
        <linearGradient id="nwLeafLight" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#86c65f" />
          <stop offset="100%" stopColor="#468639" />
        </linearGradient>
      </defs>
      <path
        d="M298 205C245 170 190 135 128 84C98 60 72 42 42 26"
        stroke="#2c4f24"
        strokeWidth="3.2"
        strokeLinecap="round"
      />
      <path
        d="M210 148C178 156 146 160 105 152"
        stroke="#365c2b"
        strokeWidth="2.4"
        strokeLinecap="round"
      />
      <path
        d="M158 108C154 78 164 46 184 22"
        stroke="#365c2b"
        strokeWidth="2.2"
        strokeLinecap="round"
      />
      <path d="M52 32C30 16 14 20 8 36C24 44 42 42 52 32Z" fill="url(#nwLeafFresh)" />
      <path d="M78 52C64 26 42 18 28 28C42 46 62 56 78 52Z" fill="url(#nwLeafDark)" />
      <path d="M84 56C66 70 46 72 34 62C48 48 68 46 84 56Z" fill="url(#nwLeafLight)" />
      <path d="M114 76C106 48 88 32 72 38C82 60 98 76 114 76Z" fill="url(#nwLeafFresh)" />
      <path d="M122 82C102 98 78 102 64 90C82 74 104 70 122 82Z" fill="url(#nwLeafDark)" />
      <path d="M158 106C136 82 126 52 140 34C158 54 166 84 158 106Z" fill="url(#nwLeafDark)" />
      <path d="M174 52C168 28 180 10 198 6C200 28 190 46 174 52Z" fill="url(#nwLeafLight)" />
      <path d="M170 72C194 64 214 48 218 30C196 34 178 50 170 72Z" fill="url(#nwLeafFresh)" />
      <path d="M152 148C136 126 112 120 94 130C110 148 134 156 152 148Z" fill="url(#nwLeafFresh)" />
      <path d="M126 156C108 176 84 182 68 172C84 154 108 148 126 156Z" fill="url(#nwLeafDark)" />
      <path d="M188 144C178 118 190 92 212 82C216 108 206 132 188 144Z" fill="url(#nwLeafLight)" />
      <path d="M214 148C224 120 248 104 270 108C258 134 236 150 214 148Z" fill="url(#nwLeafDark)" />
      <path d="M222 158C198 178 182 200 188 216C212 204 226 182 222 158Z" fill="url(#nwLeafFresh)" />
      <path d="M254 174C236 192 228 210 236 220C256 210 264 192 254 174Z" fill="url(#nwLeafDark)" />
      <path d="M258 164C274 142 290 132 300 138C294 158 278 168 258 164Z" fill="url(#nwLeafLight)" />
    </svg>
  );
}

/**
 * Shared Mindful Nutrition botanical outer frame & elevated rounded canvas
 * matching the NutriWise Home Page template across all application routes.
 */
function MindfulPageShell({
  children,
  variant = "standard",
  subtleDecor = false,
  outerClassName = "",
}) {
  const shellVariantClass =
    variant === "workspace"
      ? "home-mindful-shell--workspace"
      : variant === "wide"
        ? "home-mindful-shell--wide"
        : variant === "centered"
          ? "home-mindful-shell--centered"
          : "";

  return (
    <div className={`home-mindful-bg ${outerClassName}`}>
      <div className={`home-mindful-shell ${shellVariantClass}`}>
        <div
          className={`mindful-decor-layer ${subtleDecor ? "is-subtle" : ""}`}
          aria-hidden="true"
        >
          <img src={grapesImg} alt="" className="mindful-fruit mindful-fruit--grapes" />
          <SparkleAccent className="mindful-doodle--top-left" />
          <img src={avocadoImg} alt="" className="mindful-fruit mindful-fruit--avocado" />
          <SparkleAccent className="mindful-doodle--top-right" />
          <img src={orangeImg} alt="" className="mindful-fruit mindful-fruit--orange" />
          <OliveBranchIllustration />
        </div>

        <div className="mindful-shell-content">{children}</div>
      </div>
    </div>
  );
}

export default MindfulPageShell;
