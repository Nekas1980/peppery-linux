#!/usr/bin/env python3
"""Peppery Welcome — painel gráfico para PC Linux (GTK 4).

Protótipo autónomo. Não substitui GNOME, não instala software e não altera
configurações de sistema automaticamente.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

try:
    import gi
    gi.require_version('Gtk', '4.0')
    from gi.repository import Gdk, Gio, GLib, Gtk
except (ImportError, ValueError) as exc:
    raise SystemExit(
        'Falta GTK 4/PyGObject. No Ubuntu: sudo apt install python3-gi gir1.2-gtk-4.0\n'
        f'Detalhe: {exc}'
    )

from system_info import read_system

ROOT = Path(__file__).resolve().parent
CSS = ROOT / 'style.css'
MASCOT = ROOT / 'assets' / 'peppery-mascot.png'


def label(text: str, style: str | None = None, wrap: bool = False) -> Gtk.Label:
    widget = Gtk.Label(label=text)
    widget.set_xalign(0.0)
    widget.set_wrap(wrap)
    if style:
        widget.add_css_class(style)
    return widget


def styled_box(orientation=Gtk.Orientation.VERTICAL, spacing=12, style=None):
    widget = Gtk.Box(orientation=orientation, spacing=spacing)
    if style:
        widget.add_css_class(style)
    return widget


class PepperyWelcome(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='org.peppery.Welcome',
                         flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.window = None
        self.status = None
        self.system_grid = None

    def do_activate(self):
        if self.window is not None:
            self.window.present()
            return

        display = Gdk.Display.get_default()
        if display is not None and CSS.is_file():
            provider = Gtk.CssProvider()
            provider.load_from_path(str(CSS))
            Gtk.StyleContext.add_provider_for_display(
                display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )

        self.window = Gtk.ApplicationWindow(application=self)
        self.window.set_title('Peppery Linux · Welcome')
        self.window.set_default_size(1250, 810)
        self.window.add_css_class('peppery-window')

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        content = styled_box(spacing=18, style='main')
        content.set_margin_top(24)
        content.set_margin_bottom(24)
        content.set_margin_start(28)
        content.set_margin_end(28)
        scroll.set_child(content)
        self.window.set_child(scroll)

        self.build_header(content)
        self.build_main(content)
        self.build_actions(content)
        self.build_modules(content)

        footer = styled_box(Gtk.Orientation.HORIZONTAL, 10)
        quote = label('“Código é melhor com pimenta.”  — Peppery Linux', 'footer')
        quote.set_hexpand(True)
        footer.append(quote)
        self.status = label('Painel carregado. As alterações administrativas exigem confirmação.', 'status')
        footer.append(self.status)
        content.append(footer)

        GLib.timeout_add_seconds(60, self.update_system)
        self.window.present()

    def build_header(self, root):
        header = styled_box(Gtk.Orientation.HORIZONTAL, 24, 'header')
        brand = styled_box(spacing=0)
        brand.set_hexpand(True)
        brand.append(label('PEPPERY', 'logo'))
        brand.append(label('Peppery Linux  —  Seu OS Apimentado!', 'subtitle'))
        header.append(brand)
        tag = styled_box(spacing=1)
        tag.append(label('> SMALL', 'green'))
        tag.append(label('> HOT', 'red'))
        tag.append(label('> POWERFUL', 'green'))
        header.append(tag)
        root.append(header)

    def build_main(self, root):
        columns = styled_box(Gtk.Orientation.HORIZONTAL, 20)

        mascot_area = styled_box(spacing=12, style='panel')
        mascot_area.set_size_request(310, -1)
        mascot_area.append(label('SPICE THE TERMINAL LIFE_', 'green'))
        if MASCOT.is_file():
            picture = Gtk.Picture.new_for_filename(str(MASCOT))
            picture.set_content_fit(Gtk.ContentFit.CONTAIN)
            picture.set_can_shrink(True)
            picture.set_size_request(270, 320)
            mascot_area.append(picture)
        else:
            mascot_area.append(label('🌶️', 'mascot-fallback'))
        mascot_area.append(label('Mais que um sistema.\nÉ um tempero para as tuas ideias!',
                                 'quote', wrap=True))
        columns.append(mascot_area)

        info_panel = styled_box(spacing=12, style='panel')
        info_panel.set_hexpand(True)
        info_panel.append(label('[ SISTEMA ]', 'section-title'))
        self.system_grid = Gtk.Grid()
        self.system_grid.set_row_spacing(9)
        self.system_grid.set_column_spacing(24)
        info_panel.append(self.system_grid)
        columns.append(info_panel)
        root.append(columns)
        self.update_system()

    def update_system(self):
        if self.system_grid is None:
            return True
        child = self.system_grid.get_first_child()
        while child:
            following = child.get_next_sibling()
            self.system_grid.remove(child)
            child = following
        for row, (key, value) in enumerate(read_system().items()):
            key_label = label(key, 'field-name')
            value_label = label(str(value), 'field-value', wrap=True)
            value_label.set_hexpand(True)
            self.system_grid.attach(key_label, 0, row, 1, 1)
            self.system_grid.attach(value_label, 1, row, 1, 1)
        return True

    def build_actions(self, root):
        section = styled_box(spacing=12, style='panel')
        section.append(label('[ AÇÕES RÁPIDAS — PC LINUX ]', 'section-title'))
        section.append(label('Os comandos administrativos são copiados, não executados automaticamente.',
                             'hint', wrap=True))
        actions = Gtk.FlowBox()
        actions.set_selection_mode(Gtk.SelectionMode.NONE)
        actions.set_min_children_per_line(2)
        actions.set_max_children_per_line(3)
        actions.set_column_spacing(12)
        actions.set_row_spacing(12)
        for text, action, arg in [
            ('Atualizar sistema', self.copy_command, 'sudo apt update && sudo apt upgrade'),
            ('Instalar pacote', self.copy_command, 'sudo apt install NOME_DO_PACOTE'),
            ('Abrir Downloads', self.open_downloads, None),
            ('Abrir terminal', self.open_terminal, None),
            ('Informações do sistema', self.refresh_info, None),
            ('Sair', self.exit_app, None),
        ]:
            button = Gtk.Button(label=text)
            button.add_css_class('action-button')
            button.connect('clicked', action, arg)
            actions.append(button)
        section.append(actions)
        root.append(section)

    def build_modules(self, root):
        section = styled_box(spacing=12, style='panel')
        section.append(label('[ FERRAMENTAS PEPPERY ]', 'section-title'))
        section.append(label('Acesso a aplicações já instaladas; não instala pacotes por iniciativa própria.',
                             'hint', wrap=True))
        tools = styled_box(Gtk.Orientation.HORIZONTAL, 12)
        for name, command in (
            ('VS Code', 'code'),
            ('DBeaver', 'dbeaver'),
            ('Wireshark', 'wireshark'),
            ('Autopsy', 'autopsy'),
        ):
            button = Gtk.Button(label=name)
            button.add_css_class('tool-button')
            button.set_hexpand(True)
            button.connect('clicked', self.open_tool, command)
            tools.append(button)
        section.append(tools)
        root.append(section)

    def notify(self, message: str):
        if self.status is not None:
            self.status.set_text(message)

    def copy_command(self, _button, command: str):
        display = Gdk.Display.get_default()
        if display is None:
            self.notify('Área de transferência indisponível.')
            return
        display.get_clipboard().set_text(command)
        self.notify(f'Copiado para a área de transferência: {command}')

    def open_downloads(self, _button, _arg):
        downloads = Path.home() / 'Downloads'
        if not downloads.is_dir():
            downloads = Path.home()
        try:
            Gio.AppInfo.launch_default_for_uri(downloads.as_uri(), None)
            self.notify(f'Pasta aberta: {downloads}')
        except GLib.Error as exc:
            self.notify(f'Não foi possível abrir a pasta: {exc.message}')

    def open_terminal(self, _button, _arg):
        candidates = ('kgx', 'gnome-terminal', 'x-terminal-emulator', 'xfce4-terminal', 'xterm')
        for app in candidates:
            binary = shutil.which(app)
            if binary:
                subprocess.Popen([binary], start_new_session=True)
                self.notify(f'Terminal iniciado: {app}')
                return
        self.notify('Não foi encontrado um emulador de terminal.')

    def refresh_info(self, _button, _arg):
        self.update_system()
        self.notify('Informações do sistema atualizadas.')

    def open_tool(self, _button, command: str):
        binary = shutil.which(command)
        if binary is None:
            self.notify(f'{command} ainda não está instalado neste sistema.')
            return
        try:
            subprocess.Popen([binary], start_new_session=True)
            self.notify(f'Aplicação iniciada: {command}')
        except OSError as exc:
            self.notify(f'Falha ao iniciar {command}: {exc}')

    def exit_app(self, _button, _arg):
        self.quit()


if __name__ == '__main__':
    if sys.platform != 'linux':
        raise SystemExit('O Peppery Welcome foi desenvolvido para Linux.')
    raise SystemExit(PepperyWelcome().run(sys.argv))
