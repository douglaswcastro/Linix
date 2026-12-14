#!/usr/bin/env bash
# nome: .NET SDK
# descricao: Kit da Microsoft para C# e F#
# verificar: command -v dotnet
# palavras: csharp c#

instalar() {
  local v
  apt_atualizar
  for v in 10.0 8.0; do
    if apt_existe "dotnet-sdk-$v"; then apt_instalar "dotnet-sdk-$v"; return; fi
  done
  falhar "O .NET SDK não está disponível nos repositórios desta versão do Ubuntu."
}
remover() {
  local v
  for v in 10.0 8.0; do
    if apt_instalado "dotnet-sdk-$v"; then apt_remover "dotnet-sdk-$v"; fi
  done
}
