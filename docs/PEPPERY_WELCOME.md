# Peppery Welcome PC — protótipo GTK4

Primeiro componente gráfico funcional do Peppery Linux, inspirado no conceito visual original: fundo preto, vermelho e verde, cabeçalho PEPPERY, mascote e painel de informações do sistema.

**Importante:** é uma aplicação gráfica de boas-vindas para PC, não um sistema operativo autónomo, nem substitui GNOME, o kernel, o gestor de login ou o instalador. Não altera o Proxmox e não modifica a imagem `.img` automaticamente.

## Estrutura para juntar ao repositório `peppery-linux`

Copiar as pastas `apps/`, `scripts/install-peppery-welcome.sh` e `tests/` para a raiz do repositório existente, sem substituir os scripts atuais.

## Dependências — no Linux com ambiente gráfico

```bash
sudo apt install python3-gi gir1.2-gtk-4.0
```

## Testar no VS Code / máquina Linux com GUI

A partir da raiz do projeto `peppery-linux`:

```bash
/usr/bin/python3 apps/peppery-welcome/peppery_welcome.py
```

Se executares no Ubuntu físico, o painel mostra os **dados reais dessa máquina**. Não o confundas com o Peppery instalado na VM.

## Instalar apenas para o utilizador atual

```bash
bash scripts/install-peppery-welcome.sh
```

A aplicação aparece no menu como **Peppery Welcome**. Não requer `sudo`. Para remoção, eliminar `~/.local/share/peppery/welcome` e `~/.local/share/applications/peppery-welcome.desktop`.

## Funcionalidades

- Informação real: distribuição base, host, CPU, RAM, capacidade de disco, kernel e hora;
- Ações administrativas **copiadas**, nunca executadas automaticamente;
- Abrir terminal ou pasta Downloads;
- Botões para VS Code, DBeaver, Wireshark e Autopsy **se já estiverem instalados**;
- Tema gráfico inspirado no conceito Peppery, com mascote;
- A aplicação funciona de forma independente da compilação da imagem Ubuntu.

## Próxima etapa da distribuição

Depois de validar visualmente e funcionalmente esta aplicação, integrar os ficheiros de forma reproduzível em `image-definitions/peppery-amd64.yaml` e criar pacote `peppery-welcome` com testes, sem modificar o sistema físico às cegas.

## Testes de sintaxe

```bash
python3 -m compileall -q apps/peppery-welcome
bash -n scripts/install-peppery-welcome.sh
python3 -m unittest discover -s tests -v
```
