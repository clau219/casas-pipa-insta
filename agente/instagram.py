# -*- coding: utf-8 -*-
"""Cliente mínimo da Instagram Graph API (publicação de conteúdo + métricas).

Precisa de duas variáveis de ambiente:
  IG_USER_ID       id da conta profissional do Instagram (não é o @)
  IG_ACCESS_TOKEN  token de acesso da Página do Facebook ligada à conta
"""
import os
import time

import requests

from .config import IG_API


class ErroInstagram(RuntimeError):
    pass


class Instagram:
    def __init__(self, user_id=None, token=None):
        self.user_id = user_id or os.environ["IG_USER_ID"]
        self.token = token or os.environ["IG_ACCESS_TOKEN"]

    # ---------- baixo nível ----------
    def _req(self, metodo, caminho, **params):
        params["access_token"] = self.token
        url = f"{IG_API}/{caminho}"
        for tentativa in range(4):
            r = requests.request(metodo, url, data=params if metodo == "POST" else None,
                                 params=params if metodo == "GET" else None, timeout=60)
            if r.status_code < 500:
                break
            time.sleep(5 * (tentativa + 1))
        dados = r.json()
        if "error" in dados:
            e = dados["error"]
            raise ErroInstagram(f"{e.get('message')} (code {e.get('code')}/{e.get('error_subcode')})")
        return dados

    def _criar(self, **params):
        return self._req("POST", f"{self.user_id}/media", **params)["id"]

    def _esperar(self, container_id, limite=900):
        """Vídeos são processados pela Meta antes de poder publicar."""
        inicio = time.time()
        while time.time() - inicio < limite:
            st = self._req("GET", container_id, fields="status_code,status").get("status_code")
            if st == "FINISHED":
                return
            if st in ("ERROR", "EXPIRED"):
                info = self._req("GET", container_id, fields="status")
                raise ErroInstagram(f"Processamento falhou: {info.get('status')}")
            time.sleep(10)
        raise ErroInstagram("Tempo esgotado esperando o Instagram processar o vídeo")

    def _publicar(self, container_id):
        media_id = self._req("POST", f"{self.user_id}/media_publish", creation_id=container_id)["id"]
        info = self._req("GET", media_id, fields="permalink")
        return {"media_id": media_id, "permalink": info.get("permalink")}

    # ---------- formatos ----------
    def foto(self, url, legenda):
        c = self._criar(image_url=url, caption=legenda)
        self._esperar(c)
        return self._publicar(c)

    def reels(self, video_url, legenda, capa_url=None):
        p = dict(media_type="REELS", video_url=video_url, caption=legenda, share_to_feed="true")
        if capa_url:
            p["cover_url"] = capa_url
        c = self._criar(**p)
        self._esperar(c)
        return self._publicar(c)

    def carrossel(self, itens, legenda):
        """itens: lista de (tipo, url) com tipo 'foto' ou 'video'."""
        filhos = []
        for tipo, url in itens:
            if tipo == "video":
                f = self._criar(media_type="VIDEO", video_url=url, is_carousel_item="true")
            else:
                f = self._criar(image_url=url, is_carousel_item="true")
            self._esperar(f)
            filhos.append(f)
        c = self._criar(media_type="CAROUSEL", children=",".join(filhos), caption=legenda)
        self._esperar(c)
        return self._publicar(c)

    def story(self, url, video=False):
        p = dict(media_type="STORIES")
        p["video_url" if video else "image_url"] = url
        c = self._criar(**p)
        self._esperar(c)
        return self._publicar(c)

    # ---------- métricas ----------
    def metricas(self, media_id):
        """Devolve o que conseguir; métricas indisponíveis são ignoradas."""
        out = {}
        try:
            info = self._req("GET", media_id, fields="like_count,comments_count")
            out["curtidas"] = info.get("like_count")
            out["comentarios"] = info.get("comments_count")
        except ErroInstagram:
            pass
        for m in ("reach", "views", "saved", "shares", "total_interactions"):
            try:
                d = self._req("GET", f"{media_id}/insights", metric=m)
                out[m] = d["data"][0]["values"][0]["value"]
            except (ErroInstagram, KeyError, IndexError):
                pass
        return out
