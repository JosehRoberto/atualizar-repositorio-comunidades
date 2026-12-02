"""Handlers do menu `/comandos` — manutenção segura do clone `repositorio/`."""

import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import CallbackQueryHandler, CommandHandler, ContextTypes

from bot.config import Config
from bot.services import backup_service, escrita_service, historico_service
from bot.services.git_service import GitError, GitService

logger = logging.getLogger(__name__)

CB_MNT_STATUS = "mnt_status"
CB_MNT_SYNC = "mnt_sync"
CB_MNT_LOG = "mnt_log"
CB_MNT_RESTORE = "mnt_restore"
CB_MNT_RESTORE_OK = "mnt_restore_ok"
CB_MNT_FECHAR = "mnt_fechar"


def _autorizado(update: Update) -> bool:
    user = update.effective_user
    return bool(user and user.id in Config.TELEGRAM_ALLOWED_USER_IDS)


def _historico_path():
    return Config.PROJECT_ROOT / "bot" / "history" / "historico.jsonl"


def teclado_manutencao() -> InlineKeyboardMarkup:
    """Teclado inline com ações seguras em whitelist."""
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("📊 Status", callback_data=CB_MNT_STATUS),
                InlineKeyboardButton("🔄 Sincronizar", callback_data=CB_MNT_SYNC),
            ],
            [
                InlineKeyboardButton("📜 Últimos commits", callback_data=CB_MNT_LOG),
                InlineKeyboardButton("🧹 Descartar alterações", callback_data=CB_MNT_RESTORE),
            ],
            [InlineKeyboardButton("❌ Fechar", callback_data=CB_MNT_FECHAR)],
        ]
    )


async def _diagnosticar_se_habilitado(erro: str, servico: GitService, operacao: str) -> str:
    if not Config.llm_habilitada():
        return ""
    from bot.services import llm_assistente_service

    try:
        status_git = "\n".join(servico.alteracoes())
    except GitError:
        status_git = ""
    contexto = f"{erro}\n\nStatus:\n{status_git}" if status_git else erro
    diag = await llm_assistente_service.diagnosticar_erro_git(contexto, operacao)
    return f"\n\n🤖 Diagnóstico (IA):\n{diag}" if diag else ""


async def cmd_comandos(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Exibe o menu `/comandos` de manutenção segura."""
    if not _autorizado(update):
        await update.message.reply_text("⛔ Você não está autorizado a usar este bot.")
        return
    await update.message.reply_text(
        "🛠️ *Manutenção segura do repositório*\nEscolha uma operação:",
        reply_markup=teclado_manutencao(),
        parse_mode="Markdown",
    )


async def callback_manutencao(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Processa callbacks `mnt_*` do menu `/comandos`."""
    query = update.callback_query
    await query.answer()
    if not _autorizado(update):
        await query.message.reply_text("⛔ Você não está autorizado a usar este bot.")
        return

    data = query.data
    if data == CB_MNT_FECHAR:
        await query.message.reply_text("🛠️ Menu de manutenção fechado.")
        return

    if escrita_service.ocupado():
        await query.message.reply_text(escrita_service.MENSAGEM_OCUPADO)
        return

    servico = GitService.from_config()

    if data == CB_MNT_STATUS:
        async with escrita_service.lock_escrita():
            try:
                itens = servico.alteracoes()
                pendentes = len(servico.commits_pendentes())
            except GitError as erro:
                diag = await _diagnosticar_se_habilitado(str(erro), servico, "status")
                await query.message.reply_text(f"⚠️ Erro ao consultar status: {erro}{diag}")
                return
        linhas = [f"📊 Status (`{servico.branch}` | {pendentes} commit(s) à frente):"]
        linhas.extend(itens if itens else ["• Árvore limpa."])
        await query.message.reply_text("\n".join(linhas), parse_mode="Markdown")
        return

    if data == CB_MNT_SYNC:
        async with escrita_service.lock_escrita():
            erro = escrita_service.sincronizar_publicacao_seguro(servico)
            if erro is not None:
                diag = await _diagnosticar_se_habilitado(erro, servico, "sincronizar")
                await query.message.reply_text(f"{erro}{diag}")
                return
        await query.message.reply_text("🔄 Repositório sincronizado com o remoto.")
        return

    if data == CB_MNT_LOG:
        async with escrita_service.lock_escrita():
            try:
                commits = servico.ultimos_commits(5)
            except GitError as erro:
                await query.message.reply_text(f"⚠️ Erro ao listar commits: {erro}")
                return
        linhas = ["📜 Últimos commits:"] + [f"• `{c}`" for c in commits]
        await query.message.reply_text("\n".join(linhas), parse_mode="Markdown")
        return

    if data == CB_MNT_RESTORE:
        async with escrita_service.lock_escrita():
            itens = servico.alteracoes()
        if not itens:
            await query.message.reply_text("✅ Nenhuma alteração pendente para descartar.")
            return
        teclado = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton("✅ Confirmar descarte", callback_data=CB_MNT_RESTORE_OK),
                    InlineKeyboardButton("❌ Cancelar", callback_data=CB_MNT_FECHAR),
                ]
            ]
        )
        await query.message.reply_text(
            "⚠️ Deseja descartar as alterações não salvas?\n"
            "Um backup do README será criado antes.\n\n" + "\n".join(itens),
            reply_markup=teclado,
        )
        return

    if data == CB_MNT_RESTORE_OK:
        async with escrita_service.lock_escrita():
            backup_path = ""
            if servico.readme_pendente(Config.README_PATH):
                backup_path = str(backup_service.criar_backup(Config.README_PATH, Config.BACKUP_DIR))
            try:
                servico.descartar_alteracoes()
            except GitError as erro:
                diag = await _diagnosticar_se_habilitado(str(erro), servico, "restore")
                await query.message.reply_text(f"⚠️ Falha ao descartar: {erro}{diag}")
                return
            historico_service.registrar(
                _historico_path(),
                historico_service.RegistroHistorico(
                    acao="manutencao_restore",
                    usuario_id=query.from_user.id,
                    backup_path=backup_path or None,
                ),
            )
        msg = "🧹 Alterações descartadas com segurança."
        if backup_path:
            msg += f"\n💾 Backup prévio: `{backup_path}`"
        await query.message.reply_text(msg, parse_mode="Markdown")


def handlers_manutencao() -> list:
    """Retorna os handlers do menu `/comandos`."""
    return [
        CommandHandler("comandos", cmd_comandos),
        CallbackQueryHandler(callback_manutencao, pattern=r"^mnt_"),
    ]
