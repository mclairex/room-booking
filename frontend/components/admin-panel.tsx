"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import type { User } from "@/lib/auth-server";
import { BUSINESS_TIMEZONE } from "@/lib/availability";
import { ApiError, apiGet, apiRequest } from "@/lib/api-client";
import { Icon } from "@/components/ui/icon";

type AdminUser = User & { created_at: string };

const registeredAt = (value: string) =>
  new Intl.DateTimeFormat("pt-BR", {
    timeZone: BUSINESS_TIMEZONE,
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  }).format(new Date(value));

export function AdminPanel({ currentUserId }: { currentUserId: number }) {
  const router = useRouter();
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  const [search, setSearch] = useState("");
  const [roleFilter, setRoleFilter] = useState("all");
  const [notice, setNotice] = useState("");
  const [changingRole, setChangingRole] = useState<AdminUser | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError("");
    apiGet<AdminUser[]>("/api/users", controller.signal)
      .then(setUsers)
      .catch((error) => {
        if (controller.signal.aborted) return;
        if (error instanceof ApiError && error.status === 401) {
          router.replace("/login");
          return;
        }
        setError("Não foi possível carregar os usuários. Tente novamente.");
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [retry, router]);

  const term = search.trim().toLocaleLowerCase("pt-BR");
  const visible = users.filter(
    (user) =>
      (roleFilter === "all" || user.role === roleFilter) &&
      `${user.name} ${user.email}`.toLocaleLowerCase("pt-BR").includes(term),
  );

  return (
    <section aria-label="Painel de controle de usuários">
      <div className="filters">
        <input
          type="search"
          className="control room-search"
          aria-label="Buscar usuário"
          placeholder="Buscar por nome ou e-mail"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
        />
        <select
          className="control room-status-filter"
          aria-label="Filtrar por perfil"
          value={roleFilter}
          onChange={(event) => setRoleFilter(event.target.value)}
        >
          <option value="all">Todos os perfis</option>
          <option value="admin">Administradores</option>
          <option value="user">Usuários</option>
        </select>
      </div>
      {notice && (
        <p className="preview-message page-notice" role="status">
          {notice}
        </p>
      )}
      {loading ? (
        <p className="card empty-state" role="status">
          Carregando usuários…
        </p>
      ) : error ? (
        <div className="card empty-state" role="alert">
          <p>{error}</p>
          <button
            type="button"
            className="btn btn-outline"
            onClick={() => setRetry((value) => value + 1)}
          >
            Tentar novamente
          </button>
        </div>
      ) : !visible.length ? (
        <div className="card empty-state">
          <p>
            {users.length
              ? "Nenhum usuário corresponde à busca."
              : "Nenhum usuário cadastrado."}
          </p>
          {users.length > 0 && (
            <button
              type="button"
              className="btn btn-outline"
              onClick={() => {
                setSearch("");
                setRoleFilter("all");
              }}
            >
              Limpar filtros
            </button>
          )}
        </div>
      ) : (
        <div className="card table-card">
          <table className="data-table">
            <caption className="sr-note">Usuários cadastrados</caption>
            <thead>
              <tr>
                <th scope="col">Nome</th>
                <th scope="col">E-mail</th>
                <th scope="col">Perfil</th>
                <th scope="col">Cadastro</th>
                <th scope="col" className="cell-actions">
                  Ações
                </th>
              </tr>
            </thead>
            <tbody>
              {visible.map((user) => (
                <tr key={user.id}>
                  <td className="cell-main" data-label="Nome">
                    <strong>{user.name}</strong>
                    {user.id === currentUserId && (
                      <span className="cell-note">Você</span>
                    )}
                  </td>
                  <td data-label="E-mail">{user.email}</td>
                  <td data-label="Perfil">
                    {user.role === "admin" ? (
                      <span className="badge badge-success">
                        <Icon name="shield" />
                        Administrador
                      </span>
                    ) : (
                      <span className="badge badge-neutral">
                        <Icon name="person" />
                        Usuário
                      </span>
                    )}
                  </td>
                  <td data-label="Cadastro">{registeredAt(user.created_at)}</td>
                  <td className="cell-actions">
                    <div className="row-actions">
                      <button
                        type="button"
                        className="btn btn-outline btn-sm"
                        disabled={user.id === currentUserId}
                        title={
                          user.id === currentUserId
                            ? "Você não pode alterar o próprio perfil."
                            : undefined
                        }
                        onClick={() => {
                          setNotice("");
                          setChangingRole(user);
                        }}
                      >
                        {user.role === "admin"
                          ? "Remover admin"
                          : "Tornar admin"}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {changingRole && (
        <ChangeRoleDialog
          user={changingRole}
          onClose={() => setChangingRole(null)}
          onChanged={(updated) => {
            setChangingRole(null);
            setUsers((previous) =>
              previous.map((item) => (item.id === updated.id ? updated : item)),
            );
            setNotice(
              updated.role === "admin"
                ? `${updated.name} agora é administrador.`
                : `${updated.name} agora é um usuário comum.`,
            );
          }}
        />
      )}
    </section>
  );
}

function ChangeRoleDialog({
  user,
  onClose,
  onChanged,
}: {
  user: AdminUser;
  onClose: () => void;
  onChanged: (user: AdminUser) => void;
}) {
  const router = useRouter();
  const dialog = useRef<HTMLDialogElement>(null);
  const submitting = useRef(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const nextRole = user.role === "admin" ? "user" : "admin";

  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  async function confirm() {
    if (submitting.current) return;

    submitting.current = true;
    setBusy(true);
    setError("");

    try {
      const result = await apiRequest<AdminUser>(`/api/users/${user.id}/role`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ role: nextRole }),
      });

      onChanged(result);
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        router.replace("/login");
        return;
      }

      setError(
        error instanceof ApiError
          ? error.message
          : "Não foi possível confirmar a alteração. Atualize a lista antes de tentar novamente.",
      );
    } finally {
      submitting.current = false;
      setBusy(false);
    }
  }

  return (
    <dialog
      ref={dialog}
      className="reservation-dialog booking-dialog"
      aria-labelledby="change-role-title"
      aria-describedby="change-role-description"
      onCancel={(event) => {
        if (busy) event.preventDefault();
        else onClose();
      }}
    >
      <header className="booking-header">
        <span className="booking-header-icon">
          <Icon name="shield" />
        </span>
        <div>
          <h2 id="change-role-title">
            {nextRole === "admin"
              ? `Tornar ${user.name} administrador?`
              : `Remover privilégios de administrador de ${user.name}?`}
          </h2>
          <p id="change-role-description">
            {user.name} · {user.email}
          </p>
        </div>
        <button
          type="button"
          className="booking-close"
          aria-label="Fechar"
          disabled={busy}
          onClick={onClose}
        >
          <Icon name="close" />
        </button>
      </header>
      <div className="booking-body">
        <div className="booking-alert" role="status">
          <Icon name="alert" />
          <div>
            <strong>Perfil atual: {user.role === "admin" ? "Administrador" : "Usuário"}</strong>
            <p>
              Novo perfil: {nextRole === "admin" ? "Administrador" : "Usuário"}
            </p>
          </div>
        </div>
        {error && (
          <div className="booking-alert" role="alert">
            <Icon name="alert" />
            <div>
              <strong>Não foi possível alterar o perfil</strong>
              <p>{error}</p>
            </div>
          </div>
        )}
      </div>
      <footer className="booking-footer">
        <button
          type="button"
          className="outline-button"
          disabled={busy}
          onClick={onClose}
        >
          Cancelar
        </button>
        <button
          type="button"
          className="primary-button"
          disabled={busy}
          data-loading={busy || undefined}
          onClick={confirm}
        >
          {busy ? (
            <span className="spinner" aria-hidden="true" />
          ) : (
            <Icon name="shield" />
          )}
          {busy ? "Confirmando…" : "Confirmar alteração"}
        </button>
      </footer>
    </dialog>
  );
}
