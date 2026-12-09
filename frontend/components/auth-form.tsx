"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useRef, useState, type FormEvent } from "react";

type Mode = "login" | "register";
type Field = "name" | "email" | "password";

function Icon({
  name,
}: {
  name: "mail" | "lock" | "person" | "eye" | "check";
}) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {name === "mail" && (
        <>
          <rect x="3" y="5" width="18" height="14" rx="3" />
          <path d="m4 7 8 6 8-6" />
        </>
      )}
      {name === "lock" && (
        <>
          <rect x="5" y="10" width="14" height="11" rx="3" />
          <path d="M8 10V7a4 4 0 0 1 8 0v3M12 14v3" />
        </>
      )}
      {name === "person" && (
        <>
          <circle cx="12" cy="8" r="4" />
          <path d="M5 21v-2a7 7 0 0 1 14 0v2" />
        </>
      )}
      {name === "eye" && (
        <>
          <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" />
          <circle cx="12" cy="12" r="3" />
        </>
      )}
      {name === "check" && <path d="m5 12 4 4L19 6" />}
    </svg>
  );
}

function MeetingRoom() {
  return (
    <div className="room-illustration" aria-hidden="true">
      <div className="illustration-label">UM LUGAR PARA CONECTAR</div>
      <svg className="room-drawing" viewBox="0 0 540 310" fill="none">
        <defs>
          <pattern
            id="floor-grid"
            width="32"
            height="32"
            patternUnits="userSpaceOnUse"
          >
            <path d="M32 0H0V32" stroke="#d8e3d6" strokeWidth=".7" />
          </pattern>
        </defs>
        <rect x="42" y="25" width="456" height="254" rx="20" fill="#edf3e9" />
        <rect
          x="42"
          y="25"
          width="456"
          height="254"
          rx="20"
          fill="url(#floor-grid)"
          stroke="#adc1a5"
          strokeWidth="3"
        />
        <path d="M104 25h126m70 0h126" stroke="#cae2ea" strokeWidth="6" />
        {[174, 247, 320].map((x) => (
          <g key={x}>
            <rect x={x} y="72" width="42" height="37" rx="11" fill="#739269" />
            <rect x={x} y="201" width="42" height="37" rx="11" fill="#739269" />
          </g>
        ))}
        <rect x="116" y="135" width="40" height="42" rx="11" fill="#739269" />
        <rect x="382" y="135" width="40" height="42" rx="11" fill="#739269" />
        <rect
          x="151"
          y="105"
          width="230"
          height="101"
          rx="47"
          fill="#a7bea0"
          opacity=".4"
        />
        <rect
          x="151"
          y="100"
          width="230"
          height="101"
          rx="47"
          fill="#d5e3c9"
          stroke="#a0b795"
          strokeWidth="2"
        />
        <path d="M263 101v99" stroke="#b7cbaa" />
        <rect x="222" y="137" width="28" height="19" rx="3" fill="#809d78" />
        <rect x="226" y="140" width="20" height="11" rx="1" fill="#c8dbc0" />
        <path d="M218 158h36" stroke="#809d78" strokeWidth="3" />
        <circle cx="307" cy="151" r="10" fill="#f6f8f1" />
        <circle cx="307" cy="151" r="5" fill="#a7b89b" />
        <rect
          x="175"
          y="136"
          width="15"
          height="25"
          rx="2"
          transform="rotate(-12 175 136)"
          fill="#f9faf5"
        />
        <circle cx="85" cy="234" r="17" fill="#c4d1b9" />
        <ellipse
          cx="78"
          cy="225"
          rx="9"
          ry="19"
          transform="rotate(-35 78 225)"
          fill="#60875b"
        />
        <ellipse
          cx="92"
          cy="220"
          rx="9"
          ry="20"
          transform="rotate(28 92 220)"
          fill="#7c9d6c"
        />
        <path
          d="M498 201h-77v77m0-77a77 77 0 0 1 77 77"
          stroke="#8fa387"
          strokeWidth="1.5"
          strokeDasharray="5 5"
        />
      </svg>
      <div className="meeting-note">
        <span className="meeting-note-icon">
          <Icon name="check" />
        </span>
        <div>
          <strong>Seu próximo encontro.</strong>
          <span>No lugar certo.</span>
        </div>
        <span className="note-spark">✳</span>
      </div>
    </div>
  );
}

export function AuthForm({ mode = "login" }: { mode?: Mode }) {
  const register = mode === "register";
  const router = useRouter();
  const submitting = useRef(false);
  const [busy, setBusy] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [fieldErrors, setFieldErrors] = useState<
    Partial<Record<Field, string>>
  >({});
  const [success, setSuccess] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting.current) return;
    const form = event.currentTarget;
    const values = new FormData(form);
    const data = {
      ...(register ? { name: String(values.get("name") ?? "").trim() } : {}),
      email: String(values.get("email") ?? "")
        .trim()
        .toLowerCase(),
      password: String(values.get("password") ?? ""),
    };
    setError("");
    setFieldErrors({});
    if (register && !data.name) {
      setFieldErrors({ name: "Informe seu nome." });
      form.elements.namedItem("name") &&
        (form.elements.namedItem("name") as HTMLInputElement).focus();
      return;
    }
    submitting.current = true;
    setBusy(true);
    try {
      const response = await fetch(
        `/api/auth/${register ? "register" : "login"}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
          signal: AbortSignal.timeout(12000),
        },
      );
      const body = await response.json();
      if (!response.ok) {
        if (Array.isArray(body.detail)) {
          const errors: Partial<Record<Field, string>> = {};
          for (const item of body.detail) {
            const field = item.loc?.at(-1);
            if (["name", "email", "password"].includes(field))
              errors[field as Field] = item.msg;
          }
          setFieldErrors(errors);
          setError("Confira os campos indicados e tente novamente.");
          const first = Object.keys(errors)[0];
          if (first)
            (form.elements.namedItem(first) as HTMLInputElement)?.focus();
        } else {
          setError(
            typeof body.detail === "string"
              ? body.detail
              : "Não foi possível concluir. Tente novamente.",
          );
        }
        return;
      }
      form.reset();
      setShowPassword(false);
      if (register) setSuccess(true);
      else {
        router.replace("/agenda");
        router.refresh();
      }
    } catch {
      setError(
        "Não foi possível conectar. Confira sua conexão e tente novamente.",
      );
    } finally {
      submitting.current = false;
      setBusy(false);
    }
  }

  return (
    <main className="auth-page">
      <div className="auth-frame">
        <section className="brand-panel" aria-labelledby="brand-heading">
          <div className="brand-lockup">
            <span className="brand-mark" aria-hidden="true">
              <span />
              <span />
              <span />
              <span />
            </span>
            <span>
              sala<span className="brand-light">livre</span>
              <span className="brand-period">.</span>
            </span>
          </div>
          <div className="brand-story">
            <p className="eyebrow">MAIS CONEXÃO. MENOS COMPLICAÇÃO.</p>
            <h1 id="brand-heading">
              Boas ideias
              <br />
              precisam de <span>espaço.</span>
            </h1>
            <p className="brand-description">
              Encontre a sala certa, reúna sua equipe
              <br />e deixe as boas ideias acontecerem.
            </p>
            <MeetingRoom />
          </div>
          <div className="brand-benefits">
            <span>
              <Icon name="check" />
              Sem conflitos de horário
            </span>
            <span>
              <Icon name="check" />
              Tudo em um só lugar
            </span>
          </div>
        </section>
        <section className="auth-panel" aria-labelledby="form-heading">
          <div className="auth-panel-top">
            <span className="auth-tag">
              {register ? "CRIE SUA CONTA" : "SEU PRÓXIMO ENCONTRO COMEÇA AQUI"}
            </span>
            <span className="workspace-label">Sala Livre</span>
          </div>
          <div className="form-area">
            <div className="form-content">
              <div className="welcome-symbol" aria-hidden="true">
                <Icon name={register ? "person" : "lock"} />
              </div>
              <p className="form-eyebrow">
                {register ? "VAMOS COMEÇAR" : "BOM TER VOCÊ AQUI"}
              </p>
              <h2 id="form-heading">
                {success
                  ? "Sua conta está pronta."
                  : register
                    ? "Seu lugar está aqui."
                    : "Bem-vindo de volta."}
              </h2>
              {success ? (
                <div className="registration-success">
                  <p role="status">
                    Cadastro realizado com sucesso! Entre com seu e-mail e senha
                    para começar.
                  </p>
                  <Link
                    className="primary-button auth-login-link"
                    href="/login"
                  >
                    Entrar na minha conta
                  </Link>
                </div>
              ) : (
                <>
                  <p className="form-description">
                    {register
                      ? "Crie sua conta e abra espaço para novos encontros."
                      : "Entre na sua conta para organizar seus próximos encontros."}
                  </p>
                  <form
                    className="auth-form"
                    onSubmit={submit}
                    aria-busy={busy}
                  >
                    {register && (
                      <div className="field-group">
                        <label htmlFor="name">Nome completo</label>
                        <div className="input-wrap">
                          <Icon name="person" />
                          <input
                            id="name"
                            name="name"
                            autoComplete="name"
                            placeholder="Como podemos chamar você?"
                            maxLength={150}
                            required
                            disabled={busy}
                            aria-invalid={!!fieldErrors.name}
                            aria-describedby={
                              fieldErrors.name ? "name-error" : undefined
                            }
                          />
                        </div>
                        {fieldErrors.name && (
                          <p className="field-error" id="name-error">
                            {fieldErrors.name}
                          </p>
                        )}
                      </div>
                    )}
                    <div className="field-group">
                      <label htmlFor="email">E-mail</label>
                      <div className="input-wrap">
                        <Icon name="mail" />
                        <input
                          id="email"
                          name="email"
                          type="email"
                          autoComplete="email"
                          placeholder="voce@empresa.com"
                          maxLength={254}
                          required
                          disabled={busy}
                          aria-invalid={!!fieldErrors.email}
                          aria-describedby={
                            fieldErrors.email ? "email-error" : undefined
                          }
                        />
                      </div>
                      {fieldErrors.email && (
                        <p className="field-error" id="email-error">
                          {fieldErrors.email}
                        </p>
                      )}
                    </div>
                    <div className="field-group">
                      <label htmlFor="password">Senha</label>
                      <div className="input-wrap">
                        <Icon name="lock" />
                        <input
                          id="password"
                          name="password"
                          type={showPassword ? "text" : "password"}
                          autoComplete={
                            register ? "new-password" : "current-password"
                          }
                          placeholder={
                            register
                              ? "Pelo menos 8 caracteres"
                              : "Digite sua senha"
                          }
                          minLength={register ? 8 : 1}
                          required
                          disabled={busy}
                          aria-invalid={!!fieldErrors.password}
                          aria-describedby={
                            fieldErrors.password ? "password-error" : undefined
                          }
                        />
                        <button
                          type="button"
                          className="password-toggle"
                          onClick={() => setShowPassword(!showPassword)}
                          aria-label={
                            showPassword ? "Ocultar senha" : "Mostrar senha"
                          }
                          aria-pressed={showPassword}
                        >
                          <Icon name="eye" />
                        </button>
                      </div>
                      {fieldErrors.password && (
                        <p className="field-error" id="password-error">
                          {fieldErrors.password}
                        </p>
                      )}
                    </div>
                    {error && (
                      <p className="auth-error" role="alert">
                        {error}
                      </p>
                    )}
                    <button
                      className="primary-button"
                      type="submit"
                      disabled={busy}
                    >
                      {busy
                        ? register
                          ? "Criando sua conta…"
                          : "Entrando…"
                        : register
                          ? "Criar minha conta"
                          : "Entrar na minha conta"}
                    </button>
                  </form>
                  <p className="switch-copy">
                    {register
                      ? "Já tem uma conta?"
                      : "Ainda não tem uma conta?"}{" "}
                    <Link href={register ? "/login" : "/cadastro"}>
                      {register ? "Entrar" : "Criar conta"}
                    </Link>
                  </p>
                </>
              )}
              <div className="form-divider" />
              <div className="account-note">
                <Icon name="check" />
                <p>
                  Menos tempo organizando.
                  <br />
                  <strong>Mais tempo fazendo acontecer.</strong>
                </p>
              </div>
            </div>
          </div>
          <footer className="auth-footer">
            <span>Sala Livre</span>
            <span>Espaço para boas ideias.</span>
          </footer>
        </section>
      </div>
    </main>
  );
}
