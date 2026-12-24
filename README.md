# OrganizadaMente

**Te permite transformar os seus picos de produtividade em fluxos de produção que mantenham a constância e gerem entregas efetivas.** Um auxílio para acabar com o hábito de começar muitos projetos e não terminar nenhum.

Você conclui uma etapa por vez, tem o sentimento de estar realmente produzindo e pode testar o que já está criado antes de avançar, com as ideias novas guardadas para depois.

Plugin para o Claude Code.

## Para quem é

Pensado para mentes ativas e criativas. Tem um cuidado especial com o jeito de trabalhar que é comum entre pessoas com TDAH ou AuDHD (autismo e TDAH), mas não é exclusivo para elas.

O plugin não tenta diminuir a sua energia. Ele dá um trilho a ela: divide o projeto em partes pequenas, mantém uma só aberta e não deixa avançar enquanto ela não funciona. A ideia que surge no meio é guardada em segundos, sem se perder e sem desviar você.

> É uma ferramenta de organização de projetos. Não é tratamento, diagnóstico nem substituto de acompanhamento profissional.

## O que muda no dia a dia

| Situação | O que acontece |
|---|---|
| Você tem uma ideia no meio da etapa | Ela vai para a lista de ideias e o trabalho continua |
| Você quer começar outra coisa | A próxima etapa só abre quando a atual estiver pronta |
| O Claude diz que terminou | O teste roda sozinho. Se falhar, ele volta a corrigir |
| Só você pode conferir | A etapa espera o seu ok |
| Uma etapa fica pronta | Você vê o progresso e o que já funciona |
| O Claude responde | Vem um status curto: Feito, Em progresso e Para decidir |
| Você volta dias depois | A sessão abre com a etapa atual e o próximo passo |

## Instalação

No Claude Code:

```
/plugin marketplace add mrtheux/organizadamente
/plugin install organizadamente@organizadamente
```

Reinicie o Claude Code. É preciso ter Python 3.9 ou superior. No Windows, também o [Git for Windows](https://git-scm.com/download/win), porque os hooks usam o Bash.

## Primeiro uso

Abra o seu projeto e escreva:

```
Use a skill organizadamente para organizar este projeto em etapas.
```

O Claude propõe a ordem e pede o seu ok. A partir daí, o plugin se ativa sozinho nesse projeto.

## Como funciona

```mermaid
flowchart TD
    A[Todas as ideias] --> B[Etapas pequenas, em ordem de dependência]
    B --> C[Uma etapa aberta]
    C --> D{O teste passou?}
    D -->|não| C
    D -->|sim| E{Precisa do seu ok?}
    E -->|sim| F[Você confere]
    F -->|ajustar| C
    F -->|ok| G[Etapa pronta]
    E -->|não| G
    G --> H[Handoff e mapa atualizados]
    H --> I[Avaliar ideias guardadas]
    I --> C
```

## Como o Claude responde

Sem relatório longo com a pergunta escondida no fim:

```
Feito
- Lista de produtos na tela
- Teste passando

Em progresso
- Carrinho: falta remover itens

Para decidir
1. Frete fixo ou por região? Sugiro fixo, porque fecha hoje.
```

Quer saber mais? Peça os detalhes, e eles vêm por ordem de importância.

## O que fica no seu projeto

Tudo em uma pasta `.entrega/`:

| Arquivo | Conteúdo |
|---|---|
| `etapas.json` | Etapas, dependências, critérios, testes, ideias e pendências |
| `mapa.html` | Mapa interativo com progresso, conexões, funções e tempo |
| `handoff.md` | Objetivo, situação, arquivos, mudanças, tentativas que falharam e o que vem a seguir |
| `tokens.json` | Cores e fontes que o projeto já usa, aplicadas ao mapa |

O handoff e o mapa são gerados a cada etapa concluída. As descrições das funções ficam com um agente de modelo econômico, para gastar menos tokens.

## Privacidade e segurança

- Os scripts rodam no seu computador e não enviam dados. O mapa abre sem internet.
- As horas são estimadas pelos horários das conversas locais do Claude Code. Pausas de 1 hora ou mais não contam. Conversas em outros aplicativos ficam de fora.
- O mapa e o handoff podem conter trechos de código e o seu tempo de trabalho. Em repositório público, adicione `.entrega/` ao `.gitignore`.
- O hook executa o comando de teste definido na etapa, e só depois de ele ser autorizado neste computador com o comando `testar`. Um projeto clonado não executa testes sozinho.

## Limites

- O plugin organiza e verifica, mas o teste vale o que o critério valer. Critério vago gera etapa vaga.
- O ok manual depende de o Claude seguir a instrução de esperar por você.

## In English

**OrganizadaMente** (a play on "organized" and "mind" in Portuguese) is a Claude Code plugin for people who work in bursts of energy and ideas. It keeps one stage open at a time, runs its test before moving on, parks new ideas for later, and generates a handoff and an interactive project map. The interface is in Portuguese.

## Licença e créditos

[MIT](LICENSE). Você pode usar, modificar e distribuir, desde que mantenha o aviso de copyright, que traz estas referências:

- Autor: [@mrtheux](https://github.com/mrtheux)
- [Instituto Cogita](https://www.institutocogita.com.br)
