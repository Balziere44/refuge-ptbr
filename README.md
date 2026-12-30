# Refuge em português

Tradução do Refuge para português brasileiro, para quem ainda não lê inglês. É opcional: cada pessoa instala no próprio jogo, e nada muda para os outros.

![O aplicativo](imagens/app.png)

## Instalar

**Versão atual: 1.0.6.** O zip é o da 1.0.5, e o botão Atualizar do aplicativo traz os textos mais novos. O Microsoft Defender acusa o `Refuge PT-BR.exe` em alguns PCs, com nomes como `Wacatac.B!ml`. Não encontramos nada malicioso no programa e tratamos como alarme falso. Se acontecer com você, leia [Antivírus](#antivírus) antes de decidir.

1. [Baixe o Refuge-PT-BR.zip](https://github.com/Balziere44/refuge-ptbr/releases/latest/download/Refuge-PT-BR.zip).
2. Feche o jogo e extraia o zip inteiro na pasta dele, a mesma do `PRM.exe`. O `Refuge PT-BR.exe` e a pasta `PTBR` ficam juntos ali.
3. Dê dois cliques em `Refuge PT-BR.exe` e clique em **Instalar em português**.
4. Abra o jogo pelo patcher, como sempre.

**Apareceu "O Windows protegeu o computador"?** Essa tela azul não diz que achou vírus. Ela aparece porque o programa é novo e não tem assinatura paga. Se você baixou por esta página, clique em **Mais informações** e em **Executar assim mesmo**. Se o aviso falar em **ameaça** ou **trojan**, é outra coisa: pare e veja [Antivírus](#antivírus).

**Extraiu em outro lugar?** Também serve. Abra o aplicativo, mostre a pasta do jogo e clique em **Instalar em português**: ele copia para lá o que precisa. Guarde o aplicativo com a pasta `PTBR` dele, para atualizar e remover depois.

**Atualizar:** abra o aplicativo de novo. Se tiver versão nova, aparece o botão **Atualizar**, e um clique resolve tudo, inclusive o próprio aplicativo. Só quem tem a 1.0.4 ou uma anterior precisa baixar o zip mais uma vez.

**Remover:** abra o aplicativo e clique em **Remover**. O jogo volta para o inglês. Para apagar de vez, depois disso apague a pasta `PTBR` do jogo e o aplicativo.

## O que fica em português

![Item e skill em português](imagens/jogo.png)

Descrições de itens e skills, random options, buffs e debuffs, conversas com NPCs, conquistas, títulos, avisos do servidor, janelas e menus.

Ficam em inglês os nomes de itens, skills, classes, monstros e mapas, para você conversar com todo mundo e achar tudo no site e no market. Alguns botões do jogo são imagens e também continuam em inglês.

## Como funciona

O aplicativo liga a tradução movendo o `ptbr.asi` da pasta `PTBR` para a pasta do jogo, e desliga devolvendo o arquivo. O módulo troca o texto em inglês pela tradução na memória do jogo, só na sua tela. Ele não manda nada para o servidor. O único arquivo do jogo que muda é a lista de conquistas, e o original fica guardado para a remoção.

Quando sai um patch, o que for novo aparece em inglês até a próxima atualização da tradução.

O código está aqui: o módulo em [modulo](modulo) e o aplicativo em [app](app). A pasta [dist](dist) é de onde o aplicativo baixa as atualizações. Quase sempre são só textos. Quando o módulo ou o próprio aplicativo mudam, ele baixa o zip das [Releases](https://github.com/Balziere44/refuge-ptbr/releases) e só usa se a soma for a que o autor assinou.

## Antivírus

O programa é novo, não tem assinatura paga e troca textos na memória do jogo. Alguns antivírus desconfiam disso. O que ele faz de verdade:

- **Internet:** só baixa as atualizações, desta página do GitHub. Não envia nada seu.
- **Arquivos:** só mexe no `ptbr.asi`, na pasta `PTBR`, na lista de conquistas do jogo e nele mesmo, quando se atualiza.
- **Windows:** não mexe no registro e não inicia junto com o computador. Só pede administrador se a pasta do jogo for protegida, e pergunta antes. Os únicos programas que ele abre são o patcher do Refuge, no botão Jogar, e ele mesmo, depois de se atualizar. Os links abrem no seu navegador.

**Se ele acusar o aplicativo,** não desligue o antivírus. Mande um print para o Balziere, que explica como liberar só este programa. Antes de liberar, confira se o seu zip é o original. Se preferir não liberar, tudo bem: o jogo continua funcionando em inglês, como sempre.

Para saber se o seu zip é o original, compare a soma dele com a que está na [página da versão](https://github.com/Balziere44/refuge-ptbr/releases/latest). No PowerShell: `Get-FileHash "Refuge-PT-BR.zip"`.

**Quer conferir pelo código?** Quem monta o zip é o GitHub, não o meu computador: ele [compila o código desta página](.github/workflows/release.yml), testa com o Microsoft Defender, publica e assina um [comprovante](https://github.com/Balziere44/refuge-ptbr/attestations) de que o arquivo saiu daqui. Com o `gh` instalado: `gh attestation verify Refuge-PT-BR.zip --repo Balziere44/refuge-ptbr`.

## Achou algo errado?

Mande um print para o Balziere no Discord do Refuge ou abra uma [issue](https://github.com/Balziere44/refuge-ptbr/issues).

Projeto de fã, gratuito e sem ligação oficial com o jogo.
