import { handOffToAtlas } from "./atlas-handoff.js";

/** "Perguntar ao Atlas" on an article or protocol page: opens the
 *  conversation with that page as context. Nothing is sent until the person
 *  writes a question. */
export function AskAtlas({ route, title }) {
  return (
    <a
      className="button small"
      href="#atlas/conversa"
      onClick={() => handOffToAtlas({ content: { route, title } })}
    >
      Perguntar ao Atlas
    </a>
  );
}
