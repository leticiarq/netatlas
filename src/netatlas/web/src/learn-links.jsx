import { learnLinks } from "./learn-links-data.js";

/** Links from a tool page to the matching educational content. */
export function LearnLinks({ page }) {
  const links = learnLinks[page];
  if (!links) return null;
  return (
    <nav className="card learn-links" aria-label="Aprenda com esta ferramenta">
      <h2>Aprenda com esta ferramenta</h2>
      <ul>
        {links.map(([label, href]) => (
          <li key={label}>
            <a href={href}>{label}</a>
          </li>
        ))}
      </ul>
    </nav>
  );
}
