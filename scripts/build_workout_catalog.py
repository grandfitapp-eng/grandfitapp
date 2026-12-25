#!/usr/bin/env python3
"""
GrandFit — Reproducible Workout Exercise Catalog & Animated WebP Pipeline (T-1602)

Reads public-domain exercise metadata & frames from yuhonas/free-exercise-db,
curates & translates names, search aliases, instructions and common mistakes
into natural Brazilian Portuguese (PT-BR), generates smooth animated WebP loops
plus static reduced-motion posters, and writes backend/data/workout_exercises_br.json.

Usage:
  python3 scripts/build_workout_catalog.py \
      --source /tmp/free-exercise-db-src \
      --json-out backend/data/workout_exercises_br.json \
      --media-out frontend/public/media/exercises
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import unicodedata
import uuid
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

from workout_generator.curation import load_corrections

NAMESPACE_GRANDFIT_WORKOUT = uuid.UUID("7f34b8b2-4e7a-4b11-9c83-24c0b9a6f101")

MUSCLE_MAP: dict[str, str] = {
    "chest": "chest",
    "lats": "back",
    "middle back": "back",
    "lower back": "back",
    "traps": "back",
    "quadriceps": "quads",
    "hamstrings": "hamstrings",
    "glutes": "glutes",
    "abductors": "glutes",
    "adductors": "quads",
    "shoulders": "shoulders",
    "neck": "shoulders",
    "biceps": "biceps",
    "triceps": "triceps",
    "forearms": "forearms",
    "abdominals": "core",
    "calves": "calves",
}

EQUIPMENT_MAP: dict[str, str] = {
    "body only": "bodyweight",
    "dumbbell": "dumbbell",
    "barbell": "barbell",
    "e-z curl bar": "barbell",
    "machine": "machine",
    "cable": "cable",
    "kettlebells": "kettlebell",
    "bands": "band",
    "exercise ball": "other",
    "foam roll": "other",
    "medicine ball": "other",
    "other": "other",
    "": "bodyweight",
    None: "bodyweight",  # type: ignore[dict-item]
}

LEVEL_MAP: dict[str, str] = {
    "beginner": "beginner",
    "intermediate": "intermediate",
    "expert": "advanced",
}

# Hand-curated flagship Brazilian gym & home exercises (zero English leaks, authentic PT-BR copy)
CURATED_BR: dict[str, dict[str, Any]] = {
    "Barbell_Bench_Press_-_Medium_Grip": {
        "name_pt": "Supino reto com barra",
        "aliases": "supino reto barra peito peitoral bench press",
        "equipment": "barbell",
        "muscle_group": "chest",
        "met": 6.0,
        "instructions": [
            "Deite no banco com os pés firmes no chão, escápulas retraídas e lombar em curvatura natural.",
            "Segure a barra um pouco além da largura dos ombros e retire do suporte com os braços estendidos.",
            "Desça a barra de forma controlada até tocar levemente a linha média do peito com cotovelos a ~45°.",
            "Empurre a barra de volta até quase travar os cotovelos, soltando o ar na subida."
        ],
        "mistakes": [
            "Abrir os cotovelos a 90° sobrecarregando o ombro.",
            "Quicar a barra no peito ou tirar o quadril do banco."
        ]
    },
    "Barbell_Incline_Bench_Press_-_Medium_Grip": {
        "name_pt": "Supino inclinado com barra",
        "aliases": "supino inclinado barra peito superior",
        "equipment": "barbell",
        "muscle_group": "chest",
        "met": 6.0,
        "instructions": [
            "Ajuste o banco entre 30° e 45° e firme os pés no chão com escápulas encaixadas.",
            "Retire a barra com pegada pouco acima da largura dos ombros.",
            "Desça controladamente até a parte superior do peito, mantendo os punhos alinhados.",
            "Empurre para cima de forma firme até estender os braços."
        ],
        "mistakes": [
            "Inclinar o banco demais (acima de 45°), transferindo excesso de carga para os ombros.",
            "Perder a retração das escápulas durante a subida."
        ]
    },
    "Dumbbell_Bench_Press": {
        "name_pt": "Supino reto com halteres",
        "aliases": "supino reto halteres peito peitoral halter",
        "equipment": "dumbbell",
        "muscle_group": "chest",
        "met": 5.8,
        "instructions": [
            "Deite no banco com um halter em cada mão apoiado próximo ao peito e pés firmes no chão.",
            "Empurre os halteres para cima mantendo leve convergência sem bater um no outro.",
            "Desça de forma controlada até sentir bom alongamento no peitoral, cotovelos a ~45°.",
            "Retorne à posição inicial contraindo o peito na subida."
        ],
        "mistakes": [
            "Deixar os halteres desalinhados ou dobrar os punhos para trás.",
            "Encurtar demais a descida perdendo amplitude."
        ]
    },
    "Incline_Dumbbell_Press": {
        "name_pt": "Supino inclinado com halteres",
        "aliases": "supino inclinado halteres peito superior halter",
        "equipment": "dumbbell",
        "muscle_group": "chest",
        "met": 5.8,
        "instructions": [
            "Ajuste o banco a 30°–45°, apoie os pés firmes e posicione os halteres na linha do peito superior.",
            "Empurre para cima até quase estender totalmente os cotovelos.",
            "Desça controladamente em 2–3 segundos mantendo cotovelos levemente à frente da linha dos ombros.",
            "Expire ao subir e mantenha o tronco estável no encosto."
        ],
        "mistakes": [
            "Usar peso excessivo e descer apenas metade do caminho.",
            "Elevar os ombros em direção às orelhas."
        ]
    },
    "Dumbbell_Flyes": {
        "name_pt": "Crucifixo reto com halteres",
        "aliases": "crucifixo halteres peito abertura",
        "equipment": "dumbbell",
        "muscle_group": "chest",
        "met": 4.8,
        "instructions": [
            "Deite no banco com os halteres acima do peito, palmas voltadas uma para a outra e cotovelos levemente flexionados.",
            "Abra os braços em arco amplo até sentir alongamento confortável no peitoral.",
            "Feche os braços de volta pelo mesmo arco como se abraçasse uma árvore, concentrando a força no peito."
        ],
        "mistakes": [
            "Esticar totalmente os cotovelos gerando estresse articular.",
            "Descer além da mobilidade do ombro."
        ]
    },
    "Butterfly": {
        "name_pt": "Crucifixo na máquina (Peck Deck)",
        "aliases": "peck deck voador crucifixo maquina peito",
        "equipment": "machine",
        "muscle_group": "chest",
        "met": 4.8,
        "instructions": [
            "Ajuste o banco para que as manoplas fiquem na linha média do peito e encoste bem as costas.",
            "Feche os braços à frente contraindo o peitoral por 1 segundo.",
            "Retorne lentamente controlando a volta até alongar sem perder tensão."
        ],
        "mistakes": [
            "Soltar o peso de volta bruscamente batendo as placas.",
            "Projetar os ombros para frente ao fechar."
        ]
    },
    "Cable_Crossover": {
        "name_pt": "Crossover na polia alta",
        "aliases": "crossover polia cabo peito peitoral",
        "equipment": "cable",
        "muscle_group": "chest",
        "met": 5.0,
        "instructions": [
            "Posicione as polias no ponto alto, dê um passo à frente e incline levemente o tronco.",
            "Com cotovelos semiflexionados, traga as mãos em arco até se encontrarem na frente do quadril.",
            "Controle o retorno abrindo os braços até sentir o peitoral alongar."
        ],
        "mistakes": [
            "Transformar o movimento em um empurrão dobrando demais os cotovelos.",
            "Usar o embalo do tronco para puxar a carga."
        ]
    },
    "Leverage_Chest_Press": {
        "name_pt": "Supino na máquina articulada",
        "aliases": "supino maquina articulada peito chest press",
        "equipment": "machine",
        "muscle_group": "chest",
        "met": 5.2,
        "instructions": [
            "Ajuste o assento para que as pegadas fiquem alinhadas à linha média do peito.",
            "Mantenha escápulas encostadas no banco e empurre as manoplas à frente sem travar totalmente os cotovelos.",
            "Retorne de forma controlada até próximo ao início mantendo tensão contínua."
        ],
        "mistakes": [
            "Descolar os ombros do encosto ao final da extensão.",
            "Ajustar o banco alto ou baixo demais."
        ]
    },
    "Pushups": {
        "name_pt": "Flexão de braço",
        "aliases": "flexao de braco apoio chao peito casa peso corporal pushup",
        "equipment": "bodyweight",
        "muscle_group": "chest",
        "tracking_mode": "bodyweight_reps",
        "met": 5.5,
        "instructions": [
            "Apoie as mãos no chão pouco além da largura dos ombros com corpo alinhado da cabeça aos calcanhares.",
            "Contraia abdômen e glúteos para manter o quadril firme.",
            "Desça o peito próximo ao chão mantendo cotovelos a ~45° do tronco.",
            "Empurre o chão com força até estender os braços."
        ],
        "mistakes": [
            "Deixar o quadril cair formando arco exagerado na lombar.",
            "Abrir os cotovelos totalmente para os lados."
        ]
    },
    "Dips_-_Chest_Version": {
        "name_pt": "Paralelas para peito",
        "aliases": "paralelas mergulho peito dips",
        "equipment": "bodyweight",
        "muscle_group": "chest",
        "tracking_mode": "bodyweight_reps",
        "met": 6.0,
        "instructions": [
            "Apoie-se nas barras paralelas e incline o tronco levemente à frente com joelhos dobrados.",
            "Desça controladamente até os ombros ficarem próximos à linha dos cotovelos.",
            "Empurre para cima focando a contração no peitoral inferior."
        ],
        "mistakes": [
            "Descer rápido demais sobrecarregando a cápsula do ombro.",
            "Manter o tronco reto demais quando o foco é peitoral."
        ]
    },
    "Wide-Grip_Lat_Pulldown": {
        "name_pt": "Puxada frente aberta na polia",
        "aliases": "puxada frente puxada alta costas dorsal pulldown",
        "equipment": "cable",
        "muscle_group": "back",
        "met": 5.2,
        "instructions": [
            "Ajuste o apoio das coxas e segure a barra com pegada pronada mais aberta que os ombros.",
            "Incline levemente o tronco para trás, estufe o peito e puxe a barra em direção à parte superior do peito.",
            "Aproxime as escápulas no final da puxada e suba a barra de forma controlada até alongar as dorsais."
        ],
        "mistakes": [
            "Balançar excessivamente o tronco para trás usando impulso.",
            "Puxar a barra atrás da nuca forçando a cervical."
        ]
    },
    "Close-Grip_Front_Lat_Pulldown": {
        "name_pt": "Puxada fechada (triângulo)",
        "aliases": "puxada triangulo puxada fechada costas dorsal",
        "equipment": "cable",
        "muscle_group": "back",
        "met": 5.2,
        "instructions": [
            "Encaixe as coxas sob o apoio e segure o triângulo com palmas voltadas uma para a outra.",
            "Puxe os cotovelos para baixo e para trás levando o puxador próximo ao peito.",
            "Retorne lentamente estendendo bem os braços no topo."
        ],
        "mistakes": [
            "Encolher os ombros durante a puxada.",
            "Deixar a carga subir sem controle."
        ]
    },
    "Pullups": {
        "name_pt": "Barra fixa pronada",
        "aliases": "barra fixa costas dorsal pullup casa peso corporal",
        "equipment": "bodyweight",
        "muscle_group": "back",
        "tracking_mode": "bodyweight_reps",
        "met": 6.8,
        "instructions": [
            "Segure a barra com palmas voltadas para frente, mãos pouco além da largura dos ombros.",
            "Ative as escápulas puxando os ombros para baixo e suba o peito em direção à barra.",
            "Desça controladamente até quase estender totalmente os braços."
        ],
        "mistakes": [
            "Dar tranco com as pernas (balanço) para passar o queixo.",
            "Fazer meias repetições sem descer os braços."
        ]
    },
    "Chin-Up": {
        "name_pt": "Barra fixa supinada",
        "aliases": "barra fixa supinada costas biceps chin up",
        "equipment": "bodyweight",
        "muscle_group": "back",
        "tracking_mode": "bodyweight_reps",
        "met": 6.5,
        "instructions": [
            "Segure a barra na largura dos ombros com palmas voltadas para você.",
            "Puxe o corpo para cima levando o peito próximo à barra com cotovelos apontados para baixo.",
            "Desça de forma controlada mantendo o core estável."
        ],
        "mistakes": [
            "Arredondar os ombros para frente no topo da subida.",
            "Descer rápido demais soltando o corpo."
        ]
    },
    "Bent_Over_Barbell_Row": {
        "name_pt": "Remada curvada com barra",
        "aliases": "remada curvada barra costas dorsal",
        "equipment": "barbell",
        "muscle_group": "back",
        "met": 6.0,
        "instructions": [
            "Segure a barra na largura dos ombros, flexione levemente os joelhos e incline o tronco a ~45° com coluna neutra.",
            "Puxe a barra em direção ao umbigo conduzindo o movimento pelos cotovelos.",
            "Contraia as costas no topo e desça a barra controladamente sem arredondar a lombar."
        ],
        "mistakes": [
            "Arredondar a coluna lombar sob carga.",
            "Ficar ereto demais reduzindo a ativação das costas."
        ]
    },
    "One-Arm_Dumbbell_Row": {
        "name_pt": "Remada unilateral com halter (Serrote)",
        "aliases": "remada serrote remada unilateral halter costas dorsal",
        "equipment": "dumbbell",
        "muscle_group": "back",
        "met": 5.5,
        "instructions": [
            "Apoie uma mão e o joelho do mesmo lado no banco mantendo a coluna paralela ao chão.",
            "Segure o halter com o braço livre e puxe o cotovelo em direção ao quadril, rente ao corpo.",
            "Desça o halter de forma controlada alongando bem a dorsal antes da próxima repetição."
        ],
        "mistakes": [
            "Girar o tronco para ajudar a subir o peso.",
            "Puxar o halter reto para o ombro em vez de direcionar ao quadril."
        ]
    },
    "Seated_Cable_Rows": {
        "name_pt": "Remada baixa na polia",
        "aliases": "remada baixa polia cabo triangulo costas",
        "equipment": "cable",
        "muscle_group": "back",
        "met": 5.2,
        "instructions": [
            "Sente-se com os pés apoiados, joelhos levemente flexionados e coluna ereta.",
            "Puxe o triângulo em direção ao abdômen aproximando as escápulas sem jogar o tronco para trás.",
            "Retorne lentamente estendendo os braços sem deixar a lombar curvar."
        ],
        "mistakes": [
            "Balançar o tronco para frente e para trás a cada repetição.",
            "Elevar os ombros tensionando o trapézio superior."
        ]
    },
    "Inverted_Row": {
        "name_pt": "Remada invertida (australiana)",
        "aliases": "remada invertida australiana costas casa peso corporal",
        "equipment": "bodyweight",
        "muscle_group": "back",
        "tracking_mode": "bodyweight_reps",
        "met": 5.2,
        "instructions": [
            "Posicione-se sob uma barra baixa com mãos na largura dos ombros e corpo alinhado.",
            "Puxe o peito até tocar a barra aproximando as escápulas.",
            "Desça de forma controlada mantendo o quadril alinhado."
        ],
        "mistakes": [
            "Deixar o quadril cair durante a subida.",
            "Projetar o queixo à frente em vez de levar o peito à barra."
        ]
    },
    "Lying_T-Bar_Row": {
        "name_pt": "Remada cavalinho apoiada",
        "aliases": "remada cavalinho t-bar costas maquina",
        "equipment": "machine",
        "muscle_group": "back",
        "met": 5.5,
        "instructions": [
            "Apoie o peito firmemente na almofada e segure as manoplas com coluna alinhada.",
            "Puxe a carga fechando as escápulas no topo por um breve instante.",
            "Controle a descida até alongar as costas completamente."
        ],
        "mistakes": [
            "Tirar o peito do apoio para roubar na subida.",
            "Usar apenas os bíceps sem retrair as escápulas."
        ]
    },
    "Face_Pull": {
        "name_pt": "Face pull na polia (Corda)",
        "aliases": "face pull polia ombro posterior deltoide costas postura",
        "equipment": "cable",
        "muscle_group": "shoulders",
        "met": 4.2,
        "instructions": [
            "Ajuste a polia na altura do rosto com corda e dê um passo para trás mantendo o tronco firme.",
            "Puxe a corda em direção à testa abrindo as mãos e levando os cotovelos para trás e para o alto.",
            "Segure 1 segundo contraindo posterior de ombro e retorne lentamente."
        ],
        "mistakes": [
            "Usar carga pesada demais e inclinar o corpo todo para trás.",
            "Deixar os cotovelos caídos abaixo dos punhos."
        ]
    },
    "Hyperextensions_Back_Extensions": {
        "name_pt": "Extensão lombar no banco",
        "aliases": "hiperextensao lombar banco costas gluteos",
        "equipment": "bodyweight",
        "muscle_group": "back",
        "tracking_mode": "bodyweight_reps",
        "met": 4.2,
        "instructions": [
            "Apoie o quadril na almofada do banco romano com pés presos e mãos cruzadas no peito.",
            "Desça o tronco com a coluna neutra até sentir leve alongamento posterior.",
            "Suba contraindo glúteos e lombares até alinhar o corpo, sem hiperestender demais."
        ],
        "mistakes": [
            "Subir arqueando excessivamente a coluna para trás.",
            "Fazer o movimento rápido sem controle."
        ]
    },
    "Barbell_Shrug": {
        "name_pt": "Encolhimento de ombros com barra",
        "aliases": "encolhimento trapezio barra costas ombros",
        "equipment": "barbell",
        "muscle_group": "back",
        "met": 4.5,
        "instructions": [
            "Em pé, segure a barra à frente das coxas com braços estendidos e postura firme.",
            "Eleve os ombros reto em direção às orelhas contraindo o trapézio no topo por 1 segundo.",
            "Desça lentamente até relaxar os ombros sem girar."
        ],
        "mistakes": [
            "Rodar os ombros em círculos sob carga pesada.",
            "Dobrar os cotovelos para tentar subir o peso."
        ]
    },
    "Dumbbell_Shrug": {
        "name_pt": "Encolhimento com halteres",
        "aliases": "encolhimento trapezio halteres costas",
        "equipment": "dumbbell",
        "muscle_group": "back",
        "met": 4.5,
        "instructions": [
            "Em pé com um halter em cada mão ao lado do corpo e braços estendidos.",
            "Eleve os ombros verticalmente em direção às orelhas e segure 1 segundo no topo.",
            "Abaixe de forma controlada mantendo a cabeça alinhada."
        ],
        "mistakes": [
            "Projetar a cabeça para frente ao contrair.",
            "Fazer movimentos curtos e apressados."
        ]
    },
    "Barbell_Squat": {
        "name_pt": "Agachamento livre com barra",
        "aliases": "agachamento livre barra pernas quadriceps gluteos agacho squat",
        "equipment": "barbell",
        "muscle_group": "quads",
        "met": 6.5,
        "instructions": [
            "Posicione a barra sobre o trapézio, pés na largura dos ombros com pontas levemente abertas.",
            "Inspire travando o abdômen e agache empurrando o quadril para trás e joelhos alinhados aos pés.",
            "Desça até as coxas ficarem ao menos paralelas ao chão mantendo o peito aberto.",
            "Empurre o chão com a planta inteira dos pés para subir."
        ],
        "mistakes": [
            "Deixar os joelhos caírem para dentro (valgo dinâmico).",
            "Tirar os calcanhares do chão ou arredondar a lombar no fundo."
        ]
    },
    "Front_Barbell_Squat": {
        "name_pt": "Agachamento frontal com barra",
        "aliases": "agachamento frontal barra quadriceps pernas",
        "equipment": "barbell",
        "muscle_group": "quads",
        "met": 6.5,
        "instructions": [
            "Apoie a barra sobre os deltoides anteriores mantendo os cotovelos apontados para frente e altos.",
            "Agache com o tronco mais vertical até passar a paralela mantendo o core bem firme.",
            "Suba empurrando pelo meio do pé sem deixar os cotovelos caírem."
        ],
        "mistakes": [
            "Baixar os cotovelos fazendo a barra rolar para frente.",
            "Perder a estabilidade do tronco na saída do fundo."
        ]
    },
    "Bodyweight_Squat": {
        "name_pt": "Agachamento livre (peso corporal)",
        "aliases": "agachamento livre casa sem equipamento peso corporal pernas quadriceps",
        "equipment": "bodyweight",
        "muscle_group": "quads",
        "tracking_mode": "bodyweight_reps",
        "met": 5.2,
        "instructions": [
            "Fique em pé com pés na largura dos ombros e pontas levemente voltadas para fora.",
            "Flexione quadris e joelhos simultaneamente mantendo o peito erguido e braços à frente para equilíbrio.",
            "Desça até as coxas ficarem paralelas ao chão e suba contraindo coxas e glúteos."
        ],
        "mistakes": [
            "Descarregar o peso apenas nas pontas dos pés.",
            "Curvar as costas para frente durante a descida."
        ]
    },
    "Goblet_Squat": {
        "name_pt": "Agachamento goblet com halter",
        "aliases": "agachamento goblet halter pernas quadriceps casa",
        "equipment": "dumbbell",
        "muscle_group": "quads",
        "met": 5.8,
        "instructions": [
            "Segure um halter verticalmente junto ao peito com as duas mãos e cotovelos apontados para baixo.",
            "Agache mantendo o tronco ereto até os cotovelos passarem próximos à parte interna dos joelhos.",
            "Empurre o chão pelos calcanhares e meio do pé para retornar em pé."
        ],
        "mistakes": [
            "Afastar o halter do peito sobrecarregando a lombar.",
            "Fechar os joelhos durante a subida."
        ]
    },
    "Leg_Press": {
        "name_pt": "Leg press 45°",
        "aliases": "leg press 45 pernas quadriceps gluteos maquina",
        "equipment": "machine",
        "muscle_group": "quads",
        "met": 5.8,
        "instructions": [
            "Apoie lombar e glúteos completamente no encosto e posicione os pés na plataforma na largura dos ombros.",
            "Destrave o aparelho e desça a plataforma controladamente até os joelhos formarem ~90° sem descolar o quadril.",
            "Empurre de volta quase estendendo as pernas, sem travar os joelhos no topo."
        ],
        "mistakes": [
            "Descolar o quadril do banco ao descer demais.",
            "Hiperestender (travar totalmente) os joelhos no topo."
        ]
    },
    "Hack_Squat": {
        "name_pt": "Agachamento hack na máquina",
        "aliases": "hack squat agachamento hack maquina quadriceps pernas",
        "equipment": "machine",
        "muscle_group": "quads",
        "met": 6.0,
        "instructions": [
            "Apoie ombros e costas firmemente nas almofadas com pés posicionados à frente na plataforma.",
            "Destrave a máquina e desça controladamente mantendo joelhos alinhados aos pés.",
            "Suba empurrando com força sem travar totalmente os joelhos."
        ],
        "mistakes": [
            "Tirar os calcanhares da plataforma na descida.",
            "Usar amplitude mínima com carga excessiva."
        ]
    },
    "Leg_Extensions": {
        "name_pt": "Cadeira extensora",
        "aliases": "cadeira extensora extensora quadriceps coxa maquina",
        "equipment": "machine",
        "muscle_group": "quads",
        "met": 4.8,
        "instructions": [
            "Ajuste o encosto para que o eixo da máquina fique alinhado aos joelhos e o rolo acima dos tornozelos.",
            "Estenda as pernas até o topo segurando 1 segundo na contração máxima do quadríceps.",
            "Desça devagar controlando o peso até quase encostar as placas."
        ],
        "mistakes": [
            "Dar chutes rápidos usando impulso.",
            "Tirar o quadril do assento durante a subida."
        ]
    },
    "Lying_Leg_Curls": {
        "name_pt": "Mesa flexora",
        "aliases": "mesa flexora posterior coxa isquiotibiais maquina",
        "equipment": "machine",
        "muscle_group": "hamstrings",
        "met": 4.8,
        "instructions": [
            "Deite de barriga para baixo com o rolo logo acima dos calcanhares e joelhos logo fora do banco.",
            "Flexione os joelhos trazendo o rolo em direção aos glúteos mantendo o quadril colado ao banco.",
            "Retorne lentamente até quase estender totalmente as pernas."
        ],
        "mistakes": [
            "Levantar o quadril do banco para puxar a carga.",
            "Soltar o peso rápido na descida."
        ]
    },
    "Seated_Leg_Curl": {
        "name_pt": "Cadeira flexora",
        "aliases": "cadeira flexora posterior coxa isquiotibiais maquina",
        "equipment": "machine",
        "muscle_group": "hamstrings",
        "met": 4.8,
        "instructions": [
            "Ajuste o encosto e trave bem o apoio sobre as coxas com o rolo atrás dos tornozelos.",
            "Puxe o rolo para baixo e para trás contraindo o posterior de coxa.",
            "Controle a subida lentamente até sentir bom alongamento."
        ],
        "mistakes": [
            "Deixar a almofada da coxa frouxa perdendo estabilidade.",
            "Fazer o movimento curto sem estender bem na volta."
        ]
    },
    "Barbell_Deadlift": {
        "name_pt": "Levantamento terra convencional",
        "aliases": "levantamento terra deadlift barra posterior costas gluteos",
        "equipment": "barbell",
        "muscle_group": "hamstrings",
        "met": 6.8,
        "instructions": [
            "Posicione os pés na largura do quadril com a barra sobre o meio dos pés.",
            "Flexione quadris e joelhos, segure a barra fora das pernas, estufe o peito e trave a coluna neutra.",
            "Empurre o chão com as pernas mantendo a barra colada às canelas e coxas até ficar totalmente ereto.",
            "Desça levando o quadril para trás primeiro e só depois dobrando os joelhos."
        ],
        "mistakes": [
            "Arredondar a lombar ao tirar a barra do chão.",
            "Afastar a barra do corpo durante a subida."
        ]
    },
    "Romanian_Deadlift": {
        "name_pt": "Levantamento terra romeno (RDL)",
        "aliases": "rdl terra romeno stiff barra posterior gluteos",
        "equipment": "barbell",
        "muscle_group": "hamstrings",
        "met": 6.0,
        "instructions": [
            "Em pé segurando a barra à frente das coxas, destrave levemente os joelhos.",
            "Empurre o quadril para trás mantendo a coluna neutra e a barra deslizando rente às pernas.",
            "Desça até sentir forte alongamento nos posteriores (próximo à metade da canela) e suba contraindo os glúteos."
        ],
        "mistakes": [
            "Transformar em agachamento dobrando demais os joelhos.",
            "Curvar a coluna para tentar levar a barra até o chão."
        ]
    },
    "Stiff-Legged_Barbell_Deadlift": {
        "name_pt": "Stiff com barra",
        "aliases": "stiff barra posterior coxa gluteos",
        "equipment": "barbell",
        "muscle_group": "hamstrings",
        "met": 5.8,
        "instructions": [
            "Segure a barra na largura dos ombros com joelhos quase estendidos (sem hiperestender) e peito aberto.",
            "Incline o tronco projetando o quadril para trás enquanto a barra desce próxima às pernas.",
            "Retorne contraindo posteriores e glúteos sem arquear a lombar."
        ],
        "mistakes": [
            "Arredondar as costas na descida.",
            "Afastar a barra das pernas sobrecarregando a lombar."
        ]
    },
    "Stiff-Legged_Dumbbell_Deadlift": {
        "name_pt": "Stiff com halteres",
        "aliases": "stiff halteres posterior coxa gluteos casa",
        "equipment": "dumbbell",
        "muscle_group": "hamstrings",
        "met": 5.5,
        "instructions": [
            "Segure os halteres à frente das coxas com ombros encaixados para trás e joelhos semiflexionados.",
            "Leve o quadril para trás deslizando os halteres próximos às pernas com a coluna reta.",
            "Suba contraindo glúteos e posteriores até ficar ereto."
        ],
        "mistakes": [
            "Deixar os ombros caírem para frente.",
            "Olhar para cima forçando o pescoço."
        ]
    },
    "Barbell_Hip_Thrust": {
        "name_pt": "Elevação pélvica com barra",
        "aliases": "elevacao pelvica hip thrust gluteos barra bumbum",
        "equipment": "barbell",
        "muscle_group": "glutes",
        "met": 5.8,
        "instructions": [
            "Apoie a região abaixo das escápulas em um banco firme e posicione a barra (com proteção) sobre o quadril.",
            "Pés firmes no chão de modo que as canelas fiquem verticais no topo do movimento.",
            "Empurre o quadril para cima até alinhar ombros, quadril e joelhos, contraindo forte os glúteos por 1 segundo.",
            "Desça controladamente mantendo o queixo levemente recolhido."
        ],
        "mistakes": [
            "Arquear a lombar no topo em vez de fazer retroversão pélvica com os glúteos.",
            "Posicionar os pés muito longe ou muito perto do banco."
        ]
    },
    "Single_Leg_Glute_Bridge": {
        "name_pt": "Ponte de glúteo unilateral",
        "aliases": "ponte gluteo unilateral casa peso corporal elevacao pelvica chao",
        "equipment": "bodyweight",
        "muscle_group": "glutes",
        "tracking_mode": "bodyweight_reps",
        "met": 4.5,
        "instructions": [
            "Deite de costas com um pé apoiado no chão e a outra perna elevada.",
            "Empurre o calcanhar de apoio contra o chão elevando o quadril até alinhar o tronco.",
            "Contraia o glúteo no topo por 1 segundo e desça lentamente."
        ],
        "mistakes": [
            "Deixar o quadril girar para o lado da perna suspensa.",
            "Forçar a subida com a lombar."
        ]
    },
    "Split_Squat_with_Dumbbells": {
        "name_pt": "Agachamento búlgaro / afundo com halteres",
        "aliases": "agachamento bulgaro afundo unilateral halteres gluteos quadriceps",
        "equipment": "dumbbell",
        "muscle_group": "quads",
        "met": 5.8,
        "instructions": [
            "Segure um halter em cada mão, dê um passo largo mantendo o tronco firme e o calcanhar de trás elevado.",
            "Desça verticalmente levando o joelho de trás próximo ao chão.",
            "Empurre pelo pé da frente para retornar à posição inicial e repita do outro lado."
        ],
        "mistakes": [
            "Deixar o joelho da frente cair para dentro.",
            "Dar passo curto demais sobrecarregando o joelho."
        ]
    },
    "Dumbbell_Lunges": {
        "name_pt": "Afundo com halteres",
        "aliases": "afundo passada halteres pernas gluteos quadriceps",
        "equipment": "dumbbell",
        "muscle_group": "quads",
        "met": 5.8,
        "instructions": [
            "Em pé segurando halteres ao lado do corpo, dê um passo firme à frente.",
            "Flexione os dois joelhos até formar cerca de 90° mantendo o tronco ereto.",
            "Empurre com a perna da frente para voltar à posição inicial e alterne."
        ],
        "mistakes": [
            "Bater o joelho de trás com força no chão.",
            "Inclinar o tronco excessivamente para frente."
        ]
    },
    "Bodyweight_Walking_Lunge": {
        "name_pt": "Passada livre (peso corporal)",
        "aliases": "passada afundo caminhando casa sem equipamento peso corporal pernas",
        "equipment": "bodyweight",
        "muscle_group": "quads",
        "tracking_mode": "bodyweight_reps",
        "met": 5.5,
        "instructions": [
            "Dê um passo largo à frente mantendo o abdômen contraído e o olhar para frente.",
            "Desça o joelho de trás em direção ao chão e empurre pelo calcanhar da frente para dar o próximo passo.",
            "Mantenha o alinhamento dos joelhos durante toda a caminhada."
        ],
        "mistakes": [
            "Caminhar em linha reta demais (como corda bamba), perdendo o equilíbrio.",
            "Encurtar os passos."
        ]
    },
    "Thigh_Abductor": {
        "name_pt": "Cadeira abdutora",
        "aliases": "cadeira abdutora gluteo medio abducao maquina",
        "equipment": "machine",
        "muscle_group": "glutes",
        "met": 4.2,
        "instructions": [
            "Sente-se com as costas apoiadas e as almofadas posicionadas na lateral externa dos joelhos.",
            "Abra as pernas de forma controlada contraindo o glúteo médio por 1 segundo.",
            "Feche devagar sem deixar as placas baterem."
        ],
        "mistakes": [
            "Usar balanço do tronco para abrir a carga.",
            "Fazer o movimento muito rápido perdendo tensão."
        ]
    },
    "Thigh_Adductor": {
        "name_pt": "Cadeira adutora",
        "aliases": "cadeira adutora parte interna coxa aducao maquina",
        "equipment": "machine",
        "muscle_group": "quads",
        "met": 4.2,
        "instructions": [
            "Ajuste a amplitude confortável da máquina e apoie bem as costas.",
            "Feche as pernas lentamente contraindo a parte interna das coxas.",
            "Retorne controladamente até o ponto inicial sem perder controle."
        ],
        "mistakes": [
            "Abrir a máquina além da flexibilidade confortável.",
            "Fechar dando trancos bruscos."
        ]
    },
    "Standing_Calf_Raises": {
        "name_pt": "Panturrilha em pé na máquina",
        "aliases": "panturrilha em pe gemeos perna maquina",
        "equipment": "machine",
        "muscle_group": "calves",
        "met": 4.2,
        "instructions": [
            "Apoie a ponta dos pés na plataforma deixando os calcanhares livres e joelhos quase estendidos.",
            "Desça os calcanhares até alongar bem a panturrilha e suba ao máximo na ponta dos pés.",
            "Segure 1 segundo no topo e desça lentamente."
        ],
        "mistakes": [
            "Fazer repetições curtas quicando no fundo sem pausa.",
            "Dobrar os joelhos para ajudar na subida."
        ]
    },
    "Seated_Calf_Raise": {
        "name_pt": "Panturrilha sentado (banco sóleo)",
        "aliases": "panturrilha sentado soleo gemeos maquina",
        "equipment": "machine",
        "muscle_group": "calves",
        "met": 4.0,
        "instructions": [
            "Sente-se com as almofadas sobre a ponta das coxas e a ponta dos pés apoiada na base.",
            "Desça os calcanhares ao máximo para alongar o sóleo e suba até contrair totalmente.",
            "Controle a descida por 2 segundos antes de repetir."
        ],
        "mistakes": [
            "Quicar rapidamente usando elasticidade do tendão.",
            "Não completar a amplitude superior."
        ]
    },
    "Dumbbell_Shoulder_Press": {
        "name_pt": "Desenvolvimento de ombros com halteres",
        "aliases": "desenvolvimento ombros halteres deltoide shoulder press",
        "equipment": "dumbbell",
        "muscle_group": "shoulders",
        "met": 5.5,
        "instructions": [
            "Sentado ou em pé com abdômen firme, posicione os halteres na altura das orelhas com cotovelos levemente à frente.",
            "Empurre os halteres para cima até quase estender totalmente os braços.",
            "Desça controladamente até a linha das orelhas mantendo a lombar estável."
        ],
        "mistakes": [
            "Arquear excessivamente a lombar ao empurrar.",
            "Abrir os cotovelos totalmente para trás na linha dos ombros."
        ]
    },
    "Barbell_Shoulder_Press": {
        "name_pt": "Desenvolvimento militar com barra",
        "aliases": "desenvolvimento militar barra ombros deltoide overhead press",
        "equipment": "barbell",
        "muscle_group": "shoulders",
        "met": 5.8,
        "instructions": [
            "Em pé, segure a barra apoiada à frente dos ombros com mãos pouco além da largura dos ombros.",
            "Contraia abdômen e glúteos e empurre a barra verticalmente passando próxima ao rosto.",
            "Encaixe a cabeça levemente à frente no topo e desça com controle até a clavícula."
        ],
        "mistakes": [
            "Inclinar o tronco para trás transformando em supino em pé.",
            "Usar impulso das pernas quando o foco é estrito."
        ]
    },
    "Arnold_Dumbbell_Press": {
        "name_pt": "Desenvolvimento Arnold com halteres",
        "aliases": "desenvolvimento arnold ombros deltoide halteres",
        "equipment": "dumbbell",
        "muscle_group": "shoulders",
        "met": 5.4,
        "instructions": [
            "Inicie com os halteres à frente dos ombros e palmas voltadas para você.",
            "Enquanto empurra para cima, gire suavemente os punhos até as palmas apontarem para frente no topo.",
            "Inverta o giro durante a descida controlada."
        ],
        "mistakes": [
            "Fazer a rotação rápido demais com peso excessivo.",
            "Perder a postura da coluna."
        ]
    },
    "Side_Lateral_Raise": {
        "name_pt": "Elevação lateral com halteres",
        "aliases": "elevacao lateral ombros deltoide medial halteres",
        "equipment": "dumbbell",
        "muscle_group": "shoulders",
        "met": 4.5,
        "instructions": [
            "Em pé com um halter em cada mão ao lado do corpo e cotovelos levemente flexionados.",
            "Eleve os braços lateralmente (ligeiramente à frente no plano da escápula) até a altura dos ombros.",
            "Desça devagar controlando o peso sem soltar os braços."
        ],
        "mistakes": [
            "Balançar o tronco para jogar os halteres para cima.",
            "Subir os punhos acima dos cotovelos tensionando o trapézio."
        ]
    },
    "Front_Dumbbell_Raise": {
        "name_pt": "Elevação frontal com halteres",
        "aliases": "elevacao frontal ombros deltoide anterior halteres",
        "equipment": "dumbbell",
        "muscle_group": "shoulders",
        "met": 4.5,
        "instructions": [
            "Segure os halteres à frente das coxas com cotovelos semiflexionados.",
            "Eleve um ou ambos os braços à frente até a linha dos ombros.",
            "Desça lentamente mantendo o tronco imóvel."
        ],
        "mistakes": [
            "Jogar a lombar para trás para ganhar impulso.",
            "Elevar muito acima da linha dos ombros."
        ]
    },
    "Reverse_Flyes": {
        "name_pt": "Crucifixo inverso com halteres",
        "aliases": "crucifixo inverso posterior ombro deltoide halteres",
        "equipment": "dumbbell",
        "muscle_group": "shoulders",
        "met": 4.5,
        "instructions": [
            "Incline o tronco à frente mantendo a coluna reta e segure os halteres abaixo do peito.",
            "Abra os braços lateralmente com cotovelos semiflexionados focando no posterior de ombro.",
            "Retorne controladamente sem perder a postura do tronco."
        ],
        "mistakes": [
            "Usar carga pesada demais e dar trancos com as costas.",
            "Arredondar a coluna lombar."
        ]
    },
    "Barbell_Curl": {
        "name_pt": "Rosca direta com barra",
        "aliases": "rosca direta barra biceps braco curl",
        "equipment": "barbell",
        "muscle_group": "biceps",
        "met": 4.5,
        "instructions": [
            "Em pé segurando a barra com pegada supinada na largura dos ombros e cotovelos colados ao tronco.",
            "Flexione os cotovelos levando a barra em direção aos ombros sem balançar o corpo.",
            "Desça de forma controlada até quase estender totalmente os braços."
        ],
        "mistakes": [
            "Jogar o tronco para trás usando impulso da lombar.",
            "Avançar demais os cotovelos à frente no topo."
        ]
    },
    "Dumbbell_Bicep_Curl": {
        "name_pt": "Rosca direta com halteres",
        "aliases": "rosca direta halteres biceps braco",
        "equipment": "dumbbell",
        "muscle_group": "biceps",
        "met": 4.5,
        "instructions": [
            "Em pé com um halter em cada mão, palmas voltadas para frente e cotovelos junto ao corpo.",
            "Suba os halteres contraindo bem os bíceps no topo.",
            "Desça controladamente em 2–3 segundos."
        ],
        "mistakes": [
            "Balançar os ombros para iniciar a subida.",
            "Não descer os braços até o final."
        ]
    },
    "Dumbbell_Alternate_Bicep_Curl": {
        "name_pt": "Rosca alternada com halteres",
        "aliases": "rosca alternada halteres biceps braco",
        "equipment": "dumbbell",
        "muscle_group": "biceps",
        "met": 4.5,
        "instructions": [
            "Segure os halteres ao lado do corpo com palmas voltadas para dentro.",
            "Suba um braço por vez girando a palma para cima (supinação) durante a subida.",
            "Desça com controle e alterne para o outro braço."
        ],
        "mistakes": [
            "Inclinar o corpo para o lado oposto durante a subida.",
            "Começar o próximo braço antes de controlar a descida."
        ]
    },
    "Alternate_Hammer_Curl": {
        "name_pt": "Rosca martelo com halteres",
        "aliases": "rosca martelo halteres biceps antebraco braquial",
        "equipment": "dumbbell",
        "muscle_group": "biceps",
        "met": 4.5,
        "instructions": [
            "Em pé segurando halteres com pegada neutra (palmas voltadas uma para a outra).",
            "Flexione um cotovelo de cada vez mantendo o punho alinhado e cotovelo fixo ao lado do corpo.",
            "Desça lentamente e alterne os lados."
        ],
        "mistakes": [
            "Girar o punho durante o movimento.",
            "Balançar o tronco para levantar carga excessiva."
        ]
    },
    "Machine_Preacher_Curls": {
        "name_pt": "Rosca Scott na máquina",
        "aliases": "rosca scott maquina banco scott biceps",
        "equipment": "machine",
        "muscle_group": "biceps",
        "met": 4.2,
        "instructions": [
            "Ajuste o banco para que as axilas fiquem confortavelmente apoiadas no topo da almofada.",
            "Flexione os braços trazendo as manoplas em direção aos ombros sem tirar os cotovelos do apoio.",
            "Desça lentamente até quase estender totalmente, evitando hiperextensão brusca."
        ],
        "mistakes": [
            "Levantar os cotovelos do banco na subida.",
            "Soltar o peso no final da descida."
        ]
    },
    "Triceps_Pushdown_-_Rope_Attachment": {
        "name_pt": "Tríceps corda na polia",
        "aliases": "triceps corda polia cabo braco pushdown",
        "equipment": "cable",
        "muscle_group": "triceps",
        "met": 4.5,
        "instructions": [
            "Segure a corda na polia alta com cotovelos fixos junto às costelas e leve inclinação do tronco.",
            "Estenda os braços para baixo afastando as pontas da corda no final para contrair forte o tríceps.",
            "Suba controladamente até os antebraços passarem levemente de 90° sem mover os ombros."
        ],
        "mistakes": [
            "Abrir os cotovelos para fora durante a extensão.",
            "Usar o peso do corpo debruçando sobre a corda."
        ]
    },
    "Triceps_Pushdown": {
        "name_pt": "Tríceps barra reta na polia",
        "aliases": "triceps barra polia cabo braco pulley",
        "equipment": "cable",
        "muscle_group": "triceps",
        "met": 4.5,
        "instructions": [
            "Segure a barra na polia alta com pegada pronada e cotovelos colados ao tronco.",
            "Empurre a barra para baixo até estender totalmente os braços contraindo o tríceps.",
            "Retorne lentamente mantendo os cotovelos imóveis."
        ],
        "mistakes": [
            "Deixar os ombros subirem e descerem junto com a barra.",
            "Flexionar excessivamente os punhos."
        ]
    },
    "EZ-Bar_Skullcrusher": {
        "name_pt": "Tríceps testa com barra W",
        "aliases": "triceps testa barra w ez braco skullcrusher",
        "equipment": "barbell",
        "muscle_group": "triceps",
        "met": 4.8,
        "instructions": [
            "Deite no banco segurando a barra W acima do peito com braços levemente inclinados para trás.",
            "Flexione apenas os cotovelos descendo a barra controladamente próximo à testa ou topo da cabeça.",
            "Estenda os cotovelos retornando à posição inicial mantendo-os apontados para cima."
        ],
        "mistakes": [
            "Abrir excessivamente os cotovelos para os lados.",
            "Descer rápido demais sem controle."
        ]
    },
    "Standing_Dumbbell_Triceps_Extension": {
        "name_pt": "Tríceps francês com halter",
        "aliases": "triceps frances halter acima cabeca braco",
        "equipment": "dumbbell",
        "muscle_group": "triceps",
        "met": 4.5,
        "instructions": [
            "Segure um halter com as duas mãos acima da cabeça, cotovelos apontados para cima e fechados.",
            "Desça o halter atrás da cabeça até sentir bom alongamento do tríceps.",
            "Estenda os cotovelos retornando ao topo sem arquear a lombar."
        ],
        "mistakes": [
            "Abrir demais os cotovelos para os lados.",
            "Hiperestender a lombar durante o esforço."
        ]
    },
    "Bench_Dips": {
        "name_pt": "Tríceps no banco (mergulho)",
        "aliases": "triceps banco mergulho casa peso corporal braco",
        "equipment": "bodyweight",
        "muscle_group": "triceps",
        "tracking_mode": "bodyweight_reps",
        "met": 4.8,
        "instructions": [
            "Apoie as mãos na borda de um banco firme atrás do corpo com pernas flexionadas ou estendidas à frente.",
            "Desça o quadril rente ao banco até os cotovelos chegarem próximos a 90°.",
            "Empurre de volta até estender os braços focando no tríceps."
        ],
        "mistakes": [
            "Afastar o corpo do banco sobrecarregando a frente do ombro.",
            "Descer fundo demais além do conforto articular."
        ]
    },
    "Plank": {
        "name_pt": "Prancha abdominal isométrica",
        "aliases": "prancha abdominal core isometria casa sem equipamento plank",
        "equipment": "bodyweight",
        "muscle_group": "core",
        "tracking_mode": "duration",
        "met": 4.0,
        "instructions": [
            "Apoie os antebraços no chão sob os ombros e estenda as pernas apoiando a ponta dos pés.",
            "Contraia abdômen e glúteos mantendo o corpo em linha reta da cabeça aos calcanhares.",
            "Respire de forma constante pelo tempo alvo sem deixar o quadril cair."
        ],
        "mistakes": [
            "Deixar a lombar afundar ou levantar demais o quadril.",
            "Prender a respiração durante a sustentação."
        ]
    },
    "Crunches": {
        "name_pt": "Abdominal supra no solo",
        "aliases": "abdominal supra chao core casa peso corporal crunch",
        "equipment": "bodyweight",
        "muscle_group": "core",
        "tracking_mode": "bodyweight_reps",
        "met": 4.2,
        "instructions": [
            "Deite de costas com joelhos flexionados, pés no chão e mãos leves atrás das orelhas ou no peito.",
            "Enrole o tronco tirando as escápulas do chão ao expirar e contraindo forte o abdômen.",
            "Desça lentamente sem relaxar totalmente entre as repetições."
        ],
        "mistakes": [
            "Puxar o pescoço com as mãos.",
            "Subir usando impulso em vez de flexionar a coluna."
        ]
    },
    "Hanging_Leg_Raise": {
        "name_pt": "Abdominal infra na barra fixa",
        "aliases": "abdominal infra barra fixa elevacao pernas core",
        "equipment": "bodyweight",
        "muscle_group": "core",
        "tracking_mode": "bodyweight_reps",
        "met": 5.2,
        "instructions": [
            "Pendure-se na barra fixa com braços estendidos e tronco estável.",
            "Eleve as pernas (ou joelhos flexionados) enrolando a pelve para cima na contração.",
            "Desça lentamente controlando o balanço do corpo."
        ],
        "mistakes": [
            "Balançar o corpo inteiro para jogar as pernas para cima.",
            "Subir apenas as pernas sem enrolar a pelve."
        ]
    },
    "Cable_Crunch": {
        "name_pt": "Abdominal na polia (ajoelhado)",
        "aliases": "abdominal polia corda ajoelhado core",
        "equipment": "cable",
        "muscle_group": "core",
        "met": 4.5,
        "instructions": [
            "Ajoelhe-se diante da polia alta segurando a corda próxima às têmporas.",
            "Mantenha o quadril fixo e enrole o tronco levando os cotovelos em direção às coxas.",
            "Retorne lentamente controlando a extensão sem sentar nos calcanhares."
        ],
        "mistakes": [
            "Flexionar apenas o quadril sem enrolar o abdômen.",
            "Puxar a corda com os braços."
        ]
    },
    "Ab_Roller": {
        "name_pt": "Roda abdominal",
        "aliases": "roda abdominal ab roller core casa",
        "equipment": "other",
        "muscle_group": "core",
        "tracking_mode": "bodyweight_reps",
        "met": 5.5,
        "instructions": [
            "Ajoelhe-se sobre um colchonete segurando a roda com abdômen e glúteos contraídos.",
            "Role à frente mantendo a lombar neutra até o ponto em que consegue manter o controle total.",
            "Retorne contraindo o abdômen sem deixar o quadril cair."
        ],
        "mistakes": [
            "Deixar a lombar arquear no ponto mais distante.",
            "Ir além da força atual do core."
        ]
    },
    "Russian_Twist": {
        "name_pt": "Torção russa (oblíquos)",
        "aliases": "torcao russa obliquos abdominal core casa",
        "equipment": "bodyweight",
        "muscle_group": "core",
        "tracking_mode": "bodyweight_reps",
        "met": 4.5,
        "instructions": [
            "Sente-se inclinando o tronco levemente para trás com coluna neutra e pés apoiados ou elevados.",
            "Gire o tronco controladamente levando as mãos de um lado para o outro.",
            "Mantenha o abdômen contraído e o peito aberto durante todo o movimento."
        ],
        "mistakes": [
            "Mover apenas os braços sem girar realmente o tronco.",
            "Arredondar excessivamente a lombar."
        ]
    },
    "Dead_Bug": {
        "name_pt": "Dead bug (estabilidade do core)",
        "aliases": "dead bug core abdominal lombar casa sem equipamento",
        "equipment": "bodyweight",
        "muscle_group": "core",
        "tracking_mode": "bodyweight_reps",
        "met": 3.8,
        "instructions": [
            "Deite de costas com braços estendidos para o teto e joelhos a 90°, pressionando a lombar no chão.",
            "Estenda lentamente o braço direito para trás e a perna esquerda à frente sem tirar a lombar do solo.",
            "Retorne ao centro e alterne os lados mantendo respiração fluida."
        ],
        "mistakes": [
            "Deixar a lombar arquear quando a perna desce.",
            "Executar rápido demais sem estabilidade."
        ]
    },
    "Mountain_Climbers": {
        "name_pt": "Escalador (Mountain Climber)",
        "aliases": "escalador mountain climber cardio core casa sem equipamento",
        "equipment": "bodyweight",
        "muscle_group": "cardio",
        "tracking_mode": "duration",
        "met": 8.0,
        "instructions": [
            "Assuma posição de prancha alta com mãos abaixo dos ombros e corpo alinhado.",
            "Traga um joelho de cada vez em direção ao peito em ritmo dinâmico e controlado.",
            "Mantenha o quadril estável e o abdômen firme durante toda a série."
        ],
        "mistakes": [
            "Elevar o quadril alto demais perdendo o alinhamento.",
            "Bater os pés pesadamente perdendo controle do core."
        ]
    },
    "Burpees": {
        "name_pt": "Burpee completo",
        "aliases": "burpee cardio hiit casa sem equipamento peso corporal",
        "equipment": "bodyweight",
        "muscle_group": "cardio",
        "tracking_mode": "bodyweight_reps",
        "met": 9.0,
        "instructions": [
            "Em pé, agache apoiando as mãos no chão e leve os pés para trás entrando em prancha.",
            "Execute uma flexão (ou desça o peito ao chão), traga os pés novamente para perto das mãos.",
            "Salte verticalmente estendendo os braços acima da cabeça e amorteça a queda suavemente."
        ],
        "mistakes": [
            "Deixar a lombar despencar ao saltar para trás.",
            "Aterrissar com joelhos travados."
        ]
    },
    "Jumping_Jacks": {
        "name_pt": "Polichinelo",
        "aliases": "polichinelo cardio aquecimento casa sem equipamento",
        "equipment": "bodyweight",
        "muscle_group": "cardio",
        "tracking_mode": "duration",
        "met": 7.5,
        "instructions": [
            "Fique em pé com pés juntos e braços ao lado do corpo.",
            "Salte abrindo as pernas lateralmente enquanto eleva os braços acima da cabeça.",
            "Retorne à posição inicial mantendo aterrissagem leve na ponta dos pés."
        ],
        "mistakes": [
            "Bater os calcanhares com impacto duro.",
            "Tensionar os ombros encolhendo o pescoço."
        ]
    },
    "Rope_Jumping": {
        "name_pt": "Pular corda",
        "aliases": "pular corda cardio condicionamento casa",
        "equipment": "other",
        "muscle_group": "cardio",
        "tracking_mode": "duration",
        "met": 10.0,
        "instructions": [
            "Segure as manoplas com cotovelos próximos à cintura e gire a corda usando principalmente os punhos.",
            "Realize saltos curtos (2–4 cm) aterrissando suavemente na ponta dos pés.",
            "Mantenha a postura ereta e ritmo constante de respiração."
        ],
        "mistakes": [
            "Saltar alto demais desperdiçando energia.",
            "Girar os braços inteiros afastados do corpo."
        ]
    },
    "Running_Treadmill": {
        "name_pt": "Corrida na esteira",
        "aliases": "corrida esteira cardio aerobico correr",
        "equipment": "machine",
        "muscle_group": "cardio",
        "tracking_mode": "distance_duration",
        "met": 9.2,
        "instructions": [
            "Inicie caminhando para aquecer antes de aumentar gradualmente para a velocidade alvo.",
            "Mantenha tronco ereto, olhar à frente e passadas leves sob o centro de gravidade.",
            "Desacelere aos poucos ao final para desaquecimento."
        ],
        "mistakes": [
            "Segurar nas barras laterais prejudicando a postura natural.",
            "Dar passadas muito longas travando o calcanhar à frente."
        ]
    },
    "Bicycling_Stationary": {
        "name_pt": "Bicicleta ergométrica",
        "aliases": "bicicleta ergometrica bike cardio spinning aerobico",
        "equipment": "machine",
        "muscle_group": "cardio",
        "tracking_mode": "distance_duration",
        "met": 7.0,
        "instructions": [
            "Ajuste o selim na altura do quadril para que o joelho mantenha leve flexão no ponto mais baixo do pedal.",
            "Ajuste a resistência e pedale em cadência constante mantendo ombros relaxados.",
            "Monitore tempo e distância ao longo da sessão."
        ],
        "mistakes": [
            "Selim baixo demais sobrecarregando os joelhos.",
            "Pedalar com resistência zero quicando no banco."
        ]
    },
    "Rowing_Stationary": {
        "name_pt": "Remo ergômetro",
        "aliases": "remo ergometro cardio aerobico maquina",
        "equipment": "machine",
        "muscle_group": "cardio",
        "tracking_mode": "distance_duration",
        "met": 7.5,
        "instructions": [
            "Prenda os pés, segure a barra e comece com pernas flexionadas e braços estendidos.",
            "Empurre primeiro com as pernas, incline levemente o tronco para trás e puxe a barra até abaixo do peito.",
            "Retorne na ordem inversa: estenda braços, incline tronco e só então flexione os joelhos."
        ],
        "mistakes": [
            "Puxar com os braços antes de estender as pernas.",
            "Arredondar excessivamente a lombar no início da remada."
        ]
    },
    "Superman": {
        "name_pt": "Superman (extensão lombar no solo)",
        "aliases": "superman lombar costas casa sem equipamento peso corporal",
        "equipment": "bodyweight",
        "muscle_group": "back",
        "tracking_mode": "bodyweight_reps",
        "met": 3.5,
        "instructions": [
            "Deite de bruços com braços estendidos à frente e pernas alongadas.",
            "Eleve suavemente peito, braços e pernas do chão contraindo lombares e glúteos.",
            "Segure 1–2 segundos no topo e desça com controle."
        ],
        "mistakes": [
            "Jogar a cabeça para trás comprimindo a cervical.",
            "Subir com trancos rápidos."
        ]
    },
    "Bent_Over_Two-Dumbbell_Row": {
        "name_pt": "Remada curvada com halteres",
        "aliases": "remada curvada halteres costas dorsal casa",
        "equipment": "dumbbell",
        "muscle_group": "back",
        "met": 5.6,
        "instructions": [
            "Segure um halter em cada mão, incline o tronco a ~45° com coluna neutra e joelhos levemente dobrados.",
            "Puxe os halteres em direção à linha do quadril aproximando as escápulas.",
            "Desça lentamente até estender os braços sem curvar as costas."
        ],
        "mistakes": [
            "Arredondar a lombar durante o exercício.",
            "Puxar os pesos para o peito abrindo demais os cotovelos."
        ]
    },
    "Tricep_Dumbbell_Kickback": {
        "name_pt": "Tríceps coice com halter",
        "aliases": "triceps coice halter braco casa",
        "equipment": "dumbbell",
        "muscle_group": "triceps",
        "met": 4.2,
        "instructions": [
            "Incline o tronco apoiando uma mão no banco e eleve o cotovelo do braço de trabalho na linha das costas.",
            "Estenda o antebraço para trás até alinhar o braço, contraindo o tríceps por 1 segundo.",
            "Flexione controladamente sem deixar o cotovelo cair."
        ],
        "mistakes": [
            "Balançar o braço inteiro usando impulso.",
            "Usar carga pesada demais comprometendo a extensão completa."
        ]
    },
    "Dumbbell_Step_Ups": {
        "name_pt": "Subida no banco (Step-up) com halteres",
        "aliases": "subida banco step up halteres gluteos quadriceps casa",
        "equipment": "dumbbell",
        "muscle_group": "glutes",
        "met": 5.6,
        "instructions": [
            "Posicione-se em frente a um banco ou caixa firme segurando um halter em cada mão.",
            "Apoie todo o pé sobre o banco e suba impulsionando com a perna de cima sem empurrar com a de trás.",
            "Desça controladamente e complete as repetições antes de trocar o lado."
        ],
        "mistakes": [
            "Saltar com o pé de baixo tirando o trabalho do glúteo.",
            "Deixar o joelho colapsar para dentro."
        ]
    },
    "Incline_Dumbbell_Flyes": {
        "name_pt": "Crucifixo inclinado com halteres",
        "aliases": "crucifixo inclinado halteres peito superior",
        "equipment": "dumbbell",
        "muscle_group": "chest",
        "met": 4.8,
        "instructions": [
            "Deite no banco inclinado a 30°–45° com halteres acima do peito e cotovelos semiflexionados.",
            "Abra os braços em arco amplo até sentir alongamento no peitoral superior.",
            "Feche controladamente concentrando a contração no peito."
        ],
        "mistakes": [
            "Transformar em supino dobrando demais os cotovelos.",
            "Descer além do limite confortável do ombro."
        ]
    },
    "Close-Grip_Barbell_Bench_Press": {
        "name_pt": "Supino fechado com barra (Tríceps)",
        "aliases": "supino fechado barra triceps peito",
        "equipment": "barbell",
        "muscle_group": "triceps",
        "met": 5.8,
        "instructions": [
            "Deite no banco e segure a barra na largura dos ombros com cotovelos próximos ao tronco.",
            "Desça a barra controladamente até a parte inferior do peito.",
            "Empurre para cima focando a extensão dos tríceps."
        ],
        "mistakes": [
            "Juntar demais as mãos gerando desconforto nos punhos.",
            "Abrir os cotovelos para os lados."
        ]
    },
    "Machine_Shoulder_Military_Press": {
        "name_pt": "Desenvolvimento na máquina",
        "aliases": "desenvolvimento maquina ombros deltoide",
        "equipment": "machine",
        "muscle_group": "shoulders",
        "met": 5.2,
        "instructions": [
            "Ajuste o assento para que as pegadas comecem na linha das orelhas e apoie bem as costas.",
            "Empurre para cima até quase estender totalmente os cotovelos.",
            "Desça controladamente mantendo tensão nos ombros."
        ],
        "mistakes": [
            "Descolar a lombar do encosto durante a subida.",
            "Bater as placas no retorno."
        ]
    },
    "Seated_Side_Lateral_Raise": {
        "name_pt": "Elevação lateral sentado com halteres",
        "aliases": "elevacao lateral sentado ombros halteres",
        "equipment": "dumbbell",
        "muscle_group": "shoulders",
        "met": 4.4,
        "instructions": [
            "Sente-se na ponta do banco com coluna reta e halteres ao lado das coxas.",
            "Eleve os braços lateralmente até a altura dos ombros sem usar balanço do corpo.",
            "Desça devagar controlando todo o percurso."
        ],
        "mistakes": [
            "Inclinar o tronco para frente e para trás.",
            "Subir os ombros junto às orelhas."
        ]
    },
    "Cable_Rear_Delt_Fly": {
        "name_pt": "Crucifixo inverso na polia",
        "aliases": "crucifixo inverso polia posterior ombro deltoide",
        "equipment": "cable",
        "muscle_group": "shoulders",
        "met": 4.4,
        "instructions": [
            "Cruze as mãos segurando os cabos opostos nas polias na altura dos ombros (sem puxador).",
            "Abra os braços para trás mantendo os cotovelos levemente flexionados.",
            "Controle o retorno até cruzar levemente à frente do peito."
        ],
        "mistakes": [
            "Puxar dobrando demais os cotovelos.",
            "Usar peso excessivo perdendo o foco no posterior de ombro."
        ]
    },
    "Cable_Hammer_Curls_-_Rope_Attachment": {
        "name_pt": "Rosca martelo com corda na polia",
        "aliases": "rosca martelo corda polia biceps antebraco",
        "equipment": "cable",
        "muscle_group": "biceps",
        "met": 4.4,
        "instructions": [
            "Prenda a corda na polia baixa e segure com pegada neutra e cotovelos junto ao tronco.",
            "Flexione os braços subindo as mãos em direção aos ombros sem balançar o corpo.",
            "Desça lentamente mantendo tensão constante do cabo."
        ],
        "mistakes": [
            "Afastar os cotovelos do corpo na subida.",
            "Soltar o cabo rápido na descida."
        ]
    },
    "Decline_Barbell_Bench_Press": {
        "name_pt": "Supino declinado com barra",
        "aliases": "supino declinado barra peito inferior",
        "equipment": "barbell",
        "muscle_group": "chest",
        "met": 5.8,
        "instructions": [
            "Prenda os pés no banco declinado e deite com escápulas retraídas.",
            "Desça a barra controladamente até a linha inferior do peito.",
            "Empurre de volta até estender os braços com segurança."
        ],
        "mistakes": [
            "Descer a barra em direção ao pescoço.",
            "Quicar a barra no peito."
        ]
    },
    "Straight-Arm_Pulldown": {
        "name_pt": "Pulldown braços estendidos na polia",
        "aliases": "pulldown braco estendido polia costas dorsal pullover cabo",
        "equipment": "cable",
        "muscle_group": "back",
        "met": 4.8,
        "instructions": [
            "Segure a barra reta ou corda na polia alta com braços quase estendidos e tronco levemente inclinado.",
            "Puxe a barra em arco até encostar nas coxas contraindo intensamente as dorsais.",
            "Retorne devagar até sentir as dorsais alongarem acima da cabeça."
        ],
        "mistakes": [
            "Dobrar os cotovelos transformando em tríceps polia.",
            "Curvar a lombar durante a descida."
        ]
    },
    "Barbell_Glute_Bridge": {
        "name_pt": "Ponte de glúteo no solo com barra",
        "aliases": "ponte gluteo chao barra elevacao pelvica",
        "equipment": "barbell",
        "muscle_group": "glutes",
        "met": 5.2,
        "instructions": [
            "Deite de costas no colchonete com a barra acolchoada apoiada sobre o quadril e joelhos dobrados.",
            "Empurre pelos calcanhares elevando o quadril e contraindo forte os glúteos no topo.",
            "Desça controladamente até quase encostar o chão."
        ],
        "mistakes": [
            "Arquear excessivamente a lombar no topo.",
            "Afastar demais os pés do quadril."
        ]
    },
}

# Ordered phrase replacements for high-quality PT-BR translation of remaining ~790 exercises
MUSCLE_LABEL_PT: dict[str, str] = {
    "chest": "peitoral",
    "back": "costas e dorsais",
    "quads": "quadríceps",
    "hamstrings": "posteriores de coxa",
    "glutes": "glúteos",
    "shoulders": "ombros",
    "biceps": "bíceps",
    "triceps": "tríceps",
    "forearms": "antebraços",
    "core": "abdômen e core",
    "calves": "panturrilhas",
    "cardio": "condicionamento cardiorrespiratório",
    "mobility": "mobilidade e flexibilidade",
}

EQUIP_LABEL_PT: dict[str, str] = {
    "bodyweight": "peso corporal",
    "dumbbell": "halteres",
    "barbell": "barra",
    "machine": "máquina",
    "cable": "polia",
    "kettlebell": "kettlebell",
    "band": "elástico",
    "bench": "banco",
    "other": "acessório",
}


def strip_accents(text: str) -> str:
    return "".join(
        ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch)
    ).lower()


def slugify(raw_id: str) -> str:
    s = strip_accents(raw_id)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:96]


def load_curation() -> dict[str, dict[str, Any]]:
    """Textos escritos à mão: `CURATED_BR` mais os lotes de `scripts/workout_curation/`.

    Não há tradução automática: exercício sem texto escrito fica fora do catálogo.
    """
    curation = dict(CURATED_BR)
    for path in sorted((Path(__file__).resolve().parent / "workout_curation").glob("*.json")):
        curation.update(json.loads(path.read_text(encoding="utf-8")))
    return curation


def infer_tracking_mode(raw: dict[str, Any], muscle_group: str, equipment: str) -> str:
    name_l = raw.get("name", "").lower()
    cat = (raw.get("category") or "").lower()
    if cat == "cardio" or muscle_group == "cardio":
        if any(k in name_l for k in ("run", "bicyc", "cycl", "row", "jog", "walk", "ellipt", "stair")):
            return "distance_duration"
        return "duration"
    if cat == "stretching" or any(k in name_l for k in ("plank", "hold", "wall sit", "isometric", "hang")):
        return "duration"
    if equipment == "bodyweight":
        return "bodyweight_reps"
    return "weight_reps"


def infer_met(raw: dict[str, Any], muscle_group: str) -> float:
    cat = (raw.get("category") or "").lower()
    mech = (raw.get("mechanic") or "").lower()
    if cat == "cardio":
        return 7.8
    if cat == "plyometrics":
        return 7.5
    if cat == "stretching":
        return 2.6
    if cat in ("olympic weightlifting", "powerlifting", "strongman"):
        return 6.2
    if mech == "compound" and muscle_group in ("quads", "hamstrings", "glutes", "back", "chest"):
        return 5.8
    if mech == "compound":
        return 5.2
    return 4.3


def render_exercise_webp(task: tuple[str, list[str], str]) -> tuple[str, bool, bool]:
    slug, img_paths, media_out_str = task
    media_out = Path(media_out_str)
    anim_path = media_out / f"{slug}.webp"
    poster_path = media_out / f"{slug}-poster.webp"

    valid = [p for p in img_paths if os.path.isfile(p)]
    if not valid:
        return (slug, False, False)

    target_size = (320, 214)
    try:
        frames_base: list[Image.Image] = []
        for p in valid[:2]:
            with Image.open(p) as im:
                rgb = ImageOps.exif_transpose(im).convert("RGB")
                fitted = ImageOps.fit(rgb, target_size, method=Image.Resampling.LANCZOS)
                frames_base.append(fitted)

        # Save static poster (used under prefers-reduced-motion)
        frames_base[0].save(poster_path, format="WEBP", quality=66, method=4)

        if len(frames_base) == 2:
            f0, f1 = frames_base
            # Smooth 4-frame loop: Pos0 (900ms) -> Blend35 (150ms) -> Pos1 (900ms) -> Blend65 (150ms)
            b1 = Image.blend(f0, f1, 0.45)
            b2 = Image.blend(f1, f0, 0.45)
            f0.save(
                anim_path,
                format="WEBP",
                save_all=True,
                append_images=[b1, f1, b2],
                duration=[900, 150, 900, 150],
                loop=0,
                quality=60,
                method=4,
            )
        else:
            frames_base[0].save(anim_path, format="WEBP", quality=64, method=4)

        return (slug, True, True)
    except Exception:
        return (slug, False, False)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build GrandFit PT-BR workout catalog & WebP loops.")
    parser.add_argument("--source", default="/tmp/free-exercise-db-src")
    parser.add_argument("--json-out", default="backend/data/workout_exercises_br.json")
    parser.add_argument("--media-out", default="frontend/public/media/exercises")
    parser.add_argument(
        "--skip-media",
        action="store_true",
        help="usa os WebP que já estão em --media-out, sem gerar de novo",
    )
    parser.add_argument("--workers", type=int, default=max(2, (os.cpu_count() or 4)))
    args = parser.parse_args()

    src_root = Path(args.source)
    exercises_json = src_root / "dist" / "exercises.json"
    exercises_img_dir = src_root / "exercises"
    media_out = Path(args.media_out)
    json_out = Path(args.json_out)

    media_out.mkdir(parents=True, exist_ok=True)
    json_out.parent.mkdir(parents=True, exist_ok=True)

    curation = load_curation()
    corrections = load_corrections()
    skipped: list[str] = []
    raw_items: list[dict[str, Any]] = json.loads(exercises_json.read_text(encoding="utf-8"))
    # Exercícios que não existem na fonte: textos em workout_curation/proprios.json, imagem só da animação própria.
    raw_items += json.loads((Path(__file__).resolve().parent / "workout_own_exercises.json").read_text(encoding="utf-8"))

    render_tasks: list[tuple[str, list[str], str]] = []
    seen_slugs: set[str] = set()
    prepared: list[dict[str, Any]] = []

    for raw in raw_items:
        raw_id = raw["id"]
        curated = curation.get(raw_id)
        if curated is None:
            skipped.append(raw_id)
            continue
        slug = slugify(raw_id)
        if slug in seen_slugs:
            slug = f"{slug}-2"
        seen_slugs.add(slug)
        fix = corrections.pop(slug, {})

        cat = (raw.get("category") or "strength").lower()
        prim_raw = raw.get("primaryMuscles") or []
        sec_raw = raw.get("secondaryMuscles") or []

        if "muscle_group" in curated:
            muscle_group = curated["muscle_group"]
        elif cat == "cardio":
            muscle_group = "cardio"
        elif cat == "stretching":
            muscle_group = "mobility"
        elif prim_raw:
            muscle_group = MUSCLE_MAP.get(prim_raw[0].lower(), "core")
        else:
            muscle_group = "core"
        muscle_group = fix.get("muscle_group", muscle_group)

        if "equipment" in fix:
            equipment = fix["equipment"]
        elif "equipment" in curated:
            equipment = curated["equipment"]
        else:
            equipment = EQUIPMENT_MAP.get((raw.get("equipment") or "").lower(), "other")

        name_pt = curated["name_pt"]
        tracking_mode = fix.get("tracking_mode") or (
            curated["tracking_mode"]
            if "tracking_mode" in curated
            else infer_tracking_mode(raw, muscle_group, equipment)
        )
        met_value = (
            float(curated["met"])
            if "met" in curated
            else infer_met(raw, muscle_group)
        )
        level = LEVEL_MAP.get((raw.get("level") or "intermediate").lower(), "intermediate")
        level = fix.get("level", level)

        primary_muscles = sorted({MUSCLE_MAP.get(m.lower(), muscle_group) for m in prim_raw}) or [muscle_group]
        if "muscle_group" in fix:
            sec_raw = [*sec_raw, *prim_raw]
            primary_muscles = [muscle_group]
        secondary_muscles = sorted(
            {
                MUSCLE_MAP.get(m.lower(), "")
                for m in sec_raw
                if MUSCLE_MAP.get(m.lower(), "") and MUSCLE_MAP.get(m.lower(), "") not in primary_muscles
            }
        )

        equip_pt = EQUIP_LABEL_PT.get(equipment, "")
        muscle_pt = MUSCLE_LABEL_PT.get(muscle_group, "")
        search_text = " ".join(
            part
            for part in [
                strip_accents(name_pt),
                strip_accents(curated["aliases"]),
                strip_accents(raw["name"]),
                strip_accents(muscle_pt),
                strip_accents(equip_pt),
                muscle_group,
                equipment,
            ]
            if part
        )
        search_text = re.sub(r"\s+", " ", search_text).strip()

        imgs = [str(exercises_img_dir / rel) for rel in (raw.get("images") or [])]
        if imgs:
            render_tasks.append((slug, imgs, str(media_out)))

        ex_id = str(uuid.uuid5(NAMESPACE_GRANDFIT_WORKOUT, slug))
        prepared.append(
            {
                "id": ex_id,
                "slug": slug,
                "name_pt": name_pt,
                "search_text": search_text,
                "muscle_group": muscle_group,
                "primary_muscles": primary_muscles,
                "secondary_muscles": secondary_muscles,
                "equipment": equipment,
                "tracking_mode": tracking_mode,
                "level": level,
                "met_value": round(met_value, 2),
                "instructions_pt": curated["instructions"],
                "common_mistakes_pt": curated["mistakes"],
                "curated_priority": 1 if raw_id in CURATED_BR else 0,
            }
        )

    if corrections:
        raise SystemExit(f"Correção para exercício que não existe: {', '.join(sorted(corrections))}")
    if skipped:
        print(f"Sem texto em PT-BR, fora do catálogo: {', '.join(skipped)}")

    media_status: dict[str, tuple[bool, bool]] = {}
    if args.skip_media:
        media_status = {
            slug: ((media_out / f"{slug}.webp").is_file(), (media_out / f"{slug}-poster.webp").is_file())
            for slug, _, _ in render_tasks
        }
    else:
        print(f"Rendering {len(render_tasks)} animated WebP loops + static posters with {args.workers} workers...")
        with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as pool:
            for slug, has_anim, has_poster in pool.map(render_exercise_webp, render_tasks):
                media_status[slug] = (has_anim, has_poster)

    # Sort curated flagship exercises first so default browsing immediately shows top BR gym/home moves
    prepared.sort(key=lambda x: (-x["curated_priority"], strip_accents(x["name_pt"])))

    # Animações próprias (scripts/exercise_motion) têm prioridade sobre as fotos.
    motion_path = json_out.parent / "workout_motion.json"
    motion: dict[str, str] = json.loads(motion_path.read_text()) if motion_path.is_file() else {}

    final_catalog: list[dict[str, Any]] = []
    webp_count = 0
    for item in prepared:
        slug = item["slug"]
        has_anim, has_poster = media_status.get(slug, (False, False))
        stem = slug
        if slug in motion:
            has_anim = has_poster = True
            stem = f"{slug}-motion-{motion[slug]}"
        if has_anim:
            webp_count += 1
        final_catalog.append(
            {
                "id": item["id"],
                "slug": slug,
                "name_pt": item["name_pt"],
                "search_text": item["search_text"],
                "muscle_group": item["muscle_group"],
                "primary_muscles": item["primary_muscles"],
                "secondary_muscles": item["secondary_muscles"],
                "equipment": item["equipment"],
                "tracking_mode": item["tracking_mode"],
                "level": item["level"],
                "met_value": item["met_value"],
                "instructions_pt": item["instructions_pt"],
                "common_mistakes_pt": item["common_mistakes_pt"],
                "media_kind": "webp" if has_anim else "svg",
                "media_url": f"/media/exercises/{stem}.webp" if has_anim else None,
                "poster_url": f"/media/exercises/{stem}-poster.webp" if has_poster else None,
            }
        )

    json_out.write_text(
        json.dumps(final_catalog, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    total_media_bytes = sum(f.stat().st_size for f in media_out.glob("*.webp"))
    print(f"Wrote {len(final_catalog)} exercises to {json_out} ({json_out.stat().st_size / 1024:.1f} KB)")
    print(f"Generated {webp_count} animated WebPs + posters in {media_out} ({total_media_bytes / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    main()
