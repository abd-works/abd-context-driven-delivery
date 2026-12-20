import type { CddApi } from '@cdd/cdd-shared'
{{imports*}}

// {{root}} is the composition root of the {{title}} app (CDD tool pattern, cddAppRoot): it instantiates one generated
// client for each domain object the app shows, and the page ({{page}}) draws each with its view. Fill it in by the
// pattern's rules:
// - one-class-per-object: reach each domain object only through its own client; name no MCP tool and no route.
// - state-lives-behind-the-tool: keep no copy of a domain object's data here; the views read it through the clients.
// - domain-lives-in-python: decide nothing here; when a rule is missing, add the operation or data field to the Python
//   domain class and install again.
// Where several apps need UI logic the generator cannot produce, scaffold a hand-written client on the generated one
// (cdd-generated-client.new_cdd_hand_written_client) and instantiate it here in its place.
export class {{root}} {
  {{fields*}}

  constructor({{parameters}}) {
    {{made*}}
  }
}
