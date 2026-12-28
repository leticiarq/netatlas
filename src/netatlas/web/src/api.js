/** Keep exact integer tokens (notably IPv6 counts) beyond JavaScript precision. */
export function parseResponse(text) {
  return JSON.parse(
    text.replace(
      /"(?:\\.|[^"\\])*"|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g,
      (token) => {
        if (/^-?\d+$/.test(token) && !Number.isSafeInteger(Number(token)))
          return JSON.stringify(token);
        return token;
      },
    ),
  );
}

export class ApiError extends Error {
  constructor(message, status = 0) {
    super(message);
    this.status = status;
  }
}

/**
 * Read an NDJSON body incrementally, calling onEvent for each object. Lines
 * that are not JSON objects are ignored; a partial last line waits for more.
 */
export async function readEvents(body, onEvent) {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let pending = "";
  const emit = (line) => {
    if (!line.trim()) return;
    try {
      const event = JSON.parse(line);
      if (event && typeof event === "object" && typeof event.type === "string")
        onEvent(event);
    } catch {
      /* ignore malformed lines */
    }
  };
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    pending += decoder.decode(value, { stream: true });
    const lines = pending.split("\n");
    pending = lines.pop();
    lines.forEach(emit);
  }
  emit(pending + decoder.decode());
}

export function createApi(token, unauthorized = () => {}, fetcher = fetch) {
  const request = async function request(
    path,
    { method = "GET", body, signal, timeout = 15000 } = {},
  ) {
    if (!/^\/[a-z][a-z0-9/?=&_-]*$/.test(path))
      throw new ApiError("Caminho de API inválido.");
    const query = path.split("?")[1];
    if (
      query &&
      query.split("&").some((part) => !/^(limit|offset|port)=\d+$/.test(part))
    )
      throw new ApiError("Parâmetro de API inválido.");
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeout);
    try {
      const response = await fetcher(`/api/v1${path}`, {
        method,
        signal: signal
          ? AbortSignal.any([signal, controller.signal])
          : controller.signal,
        headers: {
          Authorization: `Bearer ${token}`,
          ...(body === undefined ? {} : { "Content-Type": "application/json" }),
        },
        ...(body === undefined ? {} : { body: JSON.stringify(body) }),
        credentials: "omit",
        mode: "same-origin",
        redirect: "error",
        referrerPolicy: "no-referrer",
        cache: "no-store",
      });
      if (response.status === 401) {
        unauthorized();
        throw new ApiError(
          "Sessão expirada ou token inválido. Conecte novamente.",
          401,
        );
      }
      let data;
      try {
        data = parseResponse(await response.text());
      } catch {
        throw new ApiError(
          "A API retornou uma resposta incompatível.",
          response.status,
        );
      }
      if (!response.ok) {
        const hint = {
          403: "Operação fora do escopo autorizado no servidor.",
          409: "Operação em andamento ou configuração incompatível com o histórico.",
          429: "Limite de requisições atingido. Aguarde antes de atualizar.",
          503: "API ou persistência ocupada. Tente consultar novamente mais tarde.",
          504: "O tempo da operação foi esgotado.",
        }[response.status];
        throw new ApiError(
          hint ||
            (typeof data.error === "string"
              ? data.error.slice(0, 200)
              : "A API rejeitou a requisição."),
          response.status,
        );
      }
      if (data.schema_version !== 1 && !Array.isArray(data.items))
        throw new ApiError("Versão de resposta não suportada.");
      return data;
    } catch (error) {
      if (error instanceof ApiError) throw error;
      if (signal?.aborted) throw new ApiError("Consulta interrompida.");
      if (controller.signal.aborted)
        throw new ApiError(
          method === "GET"
            ? "A consulta excedeu o tempo de espera."
            : "A espera terminou; a operação pode continuar no servidor. Consulte o histórico antes de repetir.",
        );
      throw new ApiError(
        "Não foi possível acessar a API. Confira se o servidor está disponível.",
      );
    } finally {
      clearTimeout(timer);
    }
  };
  /** POST with a streamed NDJSON answer (Atlas chat). No overall timeout:
   *  the server bounds the generation; the caller cancels with `signal`. */
  request.stream = async (path, { body, signal, onEvent }) => {
    if (!/^\/[a-z][a-z0-9/_-]*$/.test(path))
      throw new ApiError("Caminho de API inválido.");
    let response;
    try {
      response = await fetcher(`/api/v1${path}`, {
        method: "POST",
        signal,
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify(body),
        credentials: "omit",
        mode: "same-origin",
        redirect: "error",
        referrerPolicy: "no-referrer",
        cache: "no-store",
      });
    } catch {
      if (signal?.aborted) throw new ApiError("Resposta cancelada.");
      throw new ApiError(
        "Não foi possível acessar a API. Confira se o servidor está disponível.",
      );
    }
    if (response.status === 401) {
      unauthorized();
      throw new ApiError(
        "Sessão expirada ou token inválido. Conecte novamente.",
        401,
      );
    }
    if (!response.ok) {
      let message = "A API rejeitou a requisição.";
      try {
        const data = JSON.parse(await response.text());
        if (typeof data.error === "string") message = data.error.slice(0, 200);
      } catch {
        /* keep the generic message */
      }
      throw new ApiError(message, response.status);
    }
    try {
      await readEvents(response.body, onEvent);
    } catch {
      if (signal?.aborted) throw new ApiError("Resposta cancelada.");
      throw new ApiError("A conexão com a API foi interrompida.");
    }
  };
  return request;
}

export function formValues(event) {
  return Object.fromEntries(new FormData(event.currentTarget));
}
export function number(value, unit = "") {
  if (
    value === null ||
    value === undefined ||
    value === "" ||
    (typeof value === "number" && !Number.isFinite(value))
  )
    return "—";
  return `${typeof value === "number" ? new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 2 }).format(value) : value}${unit}`;
}
export function date(value) {
  if (value === null || value === undefined || value === "") return "—";
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime()) ? "—" : parsed.toLocaleString("pt-BR");
}
export function csv(value) {
  return value
    .split(/[,\n]/)
    .map((item) => item.trim())
    .filter(Boolean);
}
/** Relative time in Portuguese ("há 4 minutos"), with the full date as title. */
export function ago(value) {
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return "—";
  const seconds = (parsed.getTime() - Date.now()) / 1000;
  const format = new Intl.RelativeTimeFormat("pt-BR", { numeric: "auto" });
  for (const [unit, size] of [
    ["day", 86400],
    ["hour", 3600],
    ["minute", 60],
  ])
    if (Math.abs(seconds) >= size)
      return format.format(Math.round(seconds / size), unit);
  return "agora";
}
/** Bit rate with decimal prefixes; returns [value, unit] for <Metric>. */
export function bitRate(bits) {
  if (typeof bits !== "number" || !Number.isFinite(bits)) return [undefined];
  const units = ["bit/s", "kbit/s", "Mbit/s", "Gbit/s"];
  let value = bits;
  let index = 0;
  while (value >= 1000 && index < units.length - 1) {
    value /= 1000;
    index++;
  }
  return [value, ` ${units[index]}`];
}
export const uncertainty =
  "Ausência de resposta não prova indisponibilidade. Filtros, perda e limites de ICMP podem afetar a medição.";
