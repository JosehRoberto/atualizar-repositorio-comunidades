"""Testes herméticos para o menu `/comandos` de manutenção segura."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from bot.config import Config
from bot.handlers import manutencao
from bot.services.git_service import GitService


def _fake_update(uid: int = 87681147, data: str | None = None):
    msg = SimpleNamespace(reply_text=AsyncMock())
    user = SimpleNamespace(id=uid)
    if data is not None:
        query = SimpleNamespace(data=data, from_user=user, message=msg, answer=AsyncMock())
        return SimpleNamespace(effective_user=user, callback_query=query, message=msg)
    return SimpleNamespace(effective_user=user, message=msg, callback_query=None)


@pytest.mark.asyncio
async def test_comandos_bloqueia_nao_autorizado(monkeypatch):
    monkeypatch.setattr(Config, "TELEGRAM_ALLOWED_USER_IDS", [111])
    upd = _fake_update(uid=999)
    await manutencao.cmd_comandos(upd, None)
    assert "não está autorizado" in upd.message.reply_text.call_args[0][0]


@pytest.mark.asyncio
async def test_comandos_exibe_teclado(monkeypatch):
    monkeypatch.setattr(Config, "TELEGRAM_ALLOWED_USER_IDS", [111])
    upd = _fake_update(uid=111)
    await manutencao.cmd_comandos(upd, None)
    kwargs = upd.message.reply_text.call_args.kwargs
    assert kwargs["reply_markup"] is not None


@pytest.mark.asyncio
async def test_mnt_status_ocupado(monkeypatch):
    monkeypatch.setattr(Config, "TELEGRAM_ALLOWED_USER_IDS", [111])
    monkeypatch.setattr(manutencao.escrita_service, "ocupado", lambda: True)
    upd = _fake_update(uid=111, data=manutencao.CB_MNT_STATUS)
    await manutencao.callback_manutencao(upd, None)
    assert upd.callback_query.message.reply_text.call_args[0][0] == manutencao.escrita_service.MENSAGEM_OCUPADO


@pytest.mark.asyncio
async def test_mnt_restore_ok_cria_backup_antes_de_descartar(monkeypatch, tmp_path):
    monkeypatch.setattr(Config, "TELEGRAM_ALLOWED_USER_IDS", [111])
    monkeypatch.setattr(Config, "README_PATH", tmp_path / "README.md")
    monkeypatch.setattr(Config, "BACKUP_DIR", tmp_path / "backup")
    monkeypatch.setattr(manutencao, "_historico_path", lambda: tmp_path / "historico.jsonl")
    monkeypatch.setattr(manutencao.escrita_service, "ocupado", lambda: False)

    fake_srv = MagicMock(spec=GitService)
    fake_srv.readme_pendente.return_value = True
    monkeypatch.setattr(manutencao.GitService, "from_config", lambda: fake_srv)

    backup_chamado = []
    monkeypatch.setattr(
        manutencao.backup_service,
        "criar_backup",
        lambda *a, **kw: backup_chamado.append(True) or (tmp_path / "backup" / "README.bak"),
    )

    upd = _fake_update(uid=111, data=manutencao.CB_MNT_RESTORE_OK)
    await manutencao.callback_manutencao(upd, None)

    assert backup_chamado == [True]
    fake_srv.descartar_alteracoes.assert_called_once()
    assert "Backup prévio" in upd.callback_query.message.reply_text.call_args[0][0]


def test_git_service_ultimos_commits(monkeypatch, tmp_path):
    srv = GitService(
        repo_dir=tmp_path,
        repo_url="https://gitlab.com/org/repo.git",
        branch="master",
        username="oauth2",
        token="tok",
        user_name="Bot",
        user_email="bot@example.com",
    )
    proc = SimpleNamespace(stdout="abc1234 Primeiro\ndef5678 Segundo\n")
    monkeypatch.setattr(srv, "_git", lambda *args: proc)
    assert srv.ultimos_commits(2) == ["abc1234 Primeiro", "def5678 Segundo"]
