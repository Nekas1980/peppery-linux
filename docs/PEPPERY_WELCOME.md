# Peppery Welcome — GTK4 (PC) e terminal (MOTD)

Duas formas do mesmo ecrã de boas-vindas, ambas inspiradas no conceito
visual original (`assets/peppery-concept-pc.png`): fundo preto, vermelho
e verde, cabeçalho PEPPERY, mascote e painel de informações do sistema.

- **`peppery_welcome.py`** (GTK4): janela gráfica, para quem já está num
  desktop. Réplica em pixel do mockup.
- **`peppery_motd.py`** (terminal): a mesma informação e o mesmo layout,
  em ANSI puro — aparece **antes** de qualquer ambiente gráfico, logo no
  login por consola ou SSH. Integrado na imagem (`image-definitions/peppery-amd64.yaml`),
  é o primeiro ecrã que qualquer pessoa vê ao entrar no Peppery.

**Importante:** não substitui GNOME, o kernel, o gestor de login ou o
instalador. Não altera o Proxmox e não modifica a imagem `.img` fora do
processo de build documentado.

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

## Ecrã de terminal (MOTD) — testar já

```bash
python3 apps/peppery-welcome/peppery_motd.py
```

Mostra os dados reais da máquina onde correr (CPU, RAM, disco, kernel,
etc.), lidos por `system_info.py` — o mesmo módulo usado pela app GTK.

## Instalar o MOTD numa VM/servidor já a correr

```bash
sudo bash scripts/install-peppery-motd.sh
```

Fica em `/etc/update-motd.d/10-peppery` e aparece uma vez por login
(consola ou SSH), para todos os utilizadores. Para testar sem fazer
logout: `/etc/update-motd.d/10-peppery`.

## Na imagem Peppery (automático)

`image-definitions/peppery-amd64.yaml` copia `peppery_motd.py` e
`system_info.py` para `/usr/local/share/peppery/welcome/` e corre
`config/motd/peppery-enable-motd.sh` no chroot, que cria o mesmo
`/etc/update-motd.d/10-peppery`. Não precisa de nenhum passo manual numa
imagem construída com `make build`.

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
