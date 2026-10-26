# Acerto

Aplicativo web para calcular acertos de produção e emitir PDF. Sem banco de dados.

## Requisitos
- Python 3.10 ou superior
- VS Code (extensão opcional **Python**, da Microsoft)

## Instalação no VS Code (PowerShell do Windows)
Abra esta pasta no VS Code e execute no terminal:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Abra **http://127.0.0.1:5000** no navegador.

Se a ativação do ambiente virtual for bloqueada pelo PowerShell, não precisa alterar as políticas do Windows. Use diretamente:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

## Regras
- Sem opções: valor total da produção.
- Meeiro: metade do total da produção.
- Descontar caixa: R$ 1,50 por caixa, se não for meeiro.
- Meeiro + descontar caixa: metade da produção menos R$ 0,75 por caixa.
- Quantidade total de caixas só aparece no relatório se Meeiro estiver selecionado.
- O mesmo dia pode aparecer em vários lançamentos com valores diferentes.
- O navegador mantém os dados somente enquanto a página está aberta; não há histórico no servidor.

## Compartilhamento
O botão Compartilhar usa o menu nativo do celular quando o navegador aceita compartilhamento de arquivos (Web Share API). Se não aceitar, baixa o PDF para envio manual. Em geral, a Web Share API precisa de HTTPS ou contexto seguro. `localhost` serve para testes no próprio computador, mas para testar o compartilhamento no celular pode ser necessário publicar a aplicação com HTTPS.

## Observações
Para usar em produção na internet, não utilize `debug=True`: rode com um servidor de produção e HTTPS. O projeto foi preparado para testes locais.
