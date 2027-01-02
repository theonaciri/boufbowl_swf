import { assetUrl } from "./tools/website/asset-url.js";

(() => {
  const $ = (id) => document.getElementById(id);
  if (!$("restauration")) return;
  const el = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  const groups = {
    interface: "Interface",
    interactions: "Interactions",
    footsteps: "Pas & déplacements",
    ambient: "Ambiances",
    tuto: "Voix du tutoriel",
  };
  const state = {
    id: "cra-1",
    gender: 1,
    group: "classes",
    pose: "default",
    facet: "illustration",
    stadium: 0,
    musicKind: "all",
  };
  const audio = $("restoration-audio");
  audio.volume = 0.35;
  let inventory,
    activeTrack = null,
    audioContext,
    analyser,
    waveFrame;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const labels = {
    default: "Vestiaire",
    winner: "Victoire",
    versus: "Face-à-face",
    loser: "Défaite",
    "winner-default": "Victoire par forfait",
    "loser-default": "Défaite par forfait",
    draw: "Match nul",
    alternate: "Accroupi",
  };
  const portraitURL = assetUrl;
  // Original sheets supplied by the project owner: female, then male, per class.
  // Coordinates crop the sheets in the browser; the original bitmaps stay intact.
  const fieldReferences = [
    [6, 1, [[300, 45, 155, 305], [450, 0, 145, 350]]],
    [7, 1, [[615, 45, 115, 305], [730, 60, 115, 290]]],
    [10, 1, [[295, 360, 165, 335], [460, 390, 130, 305]]],
    [11, 1, [[600, 390, 125, 305], [725, 365, 130, 330]]],
    [8, 2, [[350, 50, 115, 300], [465, 50, 105, 300]]],
    [1, 2, [[565, 0, 130, 350], [700, 35, 125, 315]]],
    [3, 2, [[345, 390, 115, 305], [460, 380, 115, 315]]],
    [2, 2, [[575, 360, 130, 335], [710, 390, 110, 305]]],
    [12, 3, [[300, 10, 175, 340], [475, 65, 95, 285]]],
    [5, 3, [[580, 15, 115, 335], [695, 15, 130, 335]]],
    [13, 3, [[350, 385, 130, 310], [480, 390, 100, 305]]],
    [4, 3, [[575, 365, 130, 330], [705, 390, 125, 305]]],
  ];
  // Individual in-game references supplied by the project owner. These are
  // source screenshots, not generated portraits or restored puppet assets.
  const characterFieldReferences = {
    "hero-501": [
        "assets/site/restoration/field-references/hero-501.png",
        143,
        320
    ],
    "hero-509": [
        "assets/site/restoration/field-references/hero-509.png",
        143,
        320
    ],
    "hero-511": [
        "assets/site/restoration/field-references/hero-511.png",
        145,
        282
    ],
    "roublard-2": [
        "assets/site/restoration/field-references/roublard-2.png",
        162,
        304
    ],
    "hero-516": [
        "assets/site/restoration/field-references/hero-516.png",
        162,
        304
    ],
    "hero-505": [
        "assets/site/restoration/field-references/hero-505.png",
        202,
        390
    ],
    "hero-506": [
        "assets/site/restoration/field-references/hero-506.png",
        167,
        354
    ]
};
  function renderFieldReference(c, sex) {
    const individual = characterFieldReferences[c.id];
    const reference = fieldReferences.find(([id]) => id === c.class_id);
    const available = !!(individual || reference);
    const frame = $("character-field-reference");
    frame.hidden = !available;
    $("character-field-missing").hidden = available;
    $("character-field-label").textContent = individual
      ? `RÉFÉRENCE : ${c.name} · ${sex}`
      : reference
        ? `RÉFÉRENCE : ${c.class_name} · ${sex}${c.hero ? " (CLASSE)" : ""}`
        : `${c.class_name} · ${sex} : RÉFÉRENCE MANQUANTE`;
    if (!available) return;
    let path, sourceWidth, x, y, width, height;
    if (individual) {
      [path, width, height] = individual;
      sourceWidth = width;
      x = y = 0;
    } else {
      const [, sheet, crops] = reference;
      [x, y, width, height] = crops[c.gender === 2 ? 0 : 1];
      path = `assets/site/restoration/field-classes-${sheet}.webp`;
      sourceWidth = 1163;
    }
    const img = $("character-field-image");
    frame.style.aspectRatio = `${width} / ${height}`;
    img.src = assetUrl(path);
    img.alt = `Référence visuelle ${individual ? c.name : c.class_name}, ${sex.toLowerCase()}, orientée vers la gauche${c.hero && !individual ? " ; référence de sa classe, pas du personnage spécial" : ""}`;
    img.style.width = `${sourceWidth / width * 100}%`;
    img.style.left = `${-x / width * 100}%`;
    img.style.top = `${-y / height * 100}%`;
  }
  const metric = (found, total, label, note) => {
    const box = el("div", null, "restoration-metric");
    box.append(el("strong", `${found} / ${total}`), el("span", `${label} · ${total ? (100 * found / total).toLocaleString("fr-FR", {maximumFractionDigits: 1}) : 0} %`));
    const bar = el("progress");
    bar.max = total || 1;
    bar.value = found;
    bar.setAttribute("aria-label", `${label} : ${found} sur ${total}`);
    box.append(bar, el("small", note));
    return box;
  };
  const selected = () =>
    inventory.characters.find((c) => c.id === state.id) ||
    inventory.characters[0];
  function trackCharacterInterest(character) {
    if (!character || !window.SiteActivity) return;
    if (character.hero) window.SiteActivity.characterInterest(character.name);
    else window.SiteActivity.classInterest(character.class_name);
  }
  function choices() {
    return inventory.characters.filter(
      (c) =>
        (state.group === "heroes"
          ? !!c.hero
          : !c.hero && c.gender === state.gender) &&
        (!$("character-found-only").checked || c.body_available),
    );
  }
  function chooseCharacter(id) {
    state.id = id;
    const c = selected();
    trackCharacterInterest(c);
    if (!c.poses[state.pose]) state.pose = "default";
    renderCharacter();
    renderPicker();
  }
  function renderPicker() {
    const list = choices(),
      grid = $("character-class-grid");
    const scrollLeft = grid.scrollLeft;
    grid.replaceChildren();
    for (const c of list) {
      const b = el("button");
      b.type = "button";
      b.setAttribute(
        "aria-label",
        `${c.name}, ${c.gender === 1 ? "homme" : "femme"} : corps ${c.body_available ? "d’origine" : c.body_generated ? "généré" : "à retrouver"}`,
      );
      b.title = `${c.name} · ${c.gender === 1 ? "H" : "F"}`;
      b.setAttribute("aria-pressed", String(c.id === state.id));
      const image = el("img");
      image.src = assetUrl(c.icon);
      image.alt = "";
      image.width = 133;
      image.height = 160;
      image.loading = "lazy";
      b.append(
        image,
        el("span", null, "character-dot" + (c.body_available ? " found" : c.body_generated ? " generated" : "")),
      );
      b.onclick = () => chooseCharacter(c.id);
      grid.append(b);
    }
    if (!list.length)
      grid.append(
        el(
          "p",
          "Aucun corps d’origine retrouvé dans cette sélection. Décochez la case pour voir les autres.",
          "empty-picker",
        ),
      );
    // Keep the active icon visible in the mobile horizontal selector.
    grid.scrollLeft = scrollLeft;
    const active = grid.querySelector('[aria-pressed="true"]');
    if (active && getComputedStyle(grid).gridAutoFlow === "column") {
      const icon = active.getBoundingClientRect(), strip = grid.getBoundingClientRect();
      if (icon.left < strip.left || icon.right > strip.right)
        grid.scrollLeft += icon.left - strip.left - (grid.clientWidth - icon.width) / 2;
    }
    $("character-picker-count").textContent =
      `${list.length} ${state.group === "heroes" ? "légende(s)" : "variante(s)"} dans cette sélection.`;
    for (const button of document.querySelectorAll("[data-gender]")) {
      button.disabled = state.group === "heroes";
      button.setAttribute(
        "aria-pressed",
        String(Number(button.dataset.gender) === state.gender),
      );
    }
    $("pick-classes").setAttribute(
      "aria-pressed",
      String(state.group === "classes"),
    );
    $("pick-heroes").setAttribute(
      "aria-pressed",
      String(state.group === "heroes"),
    );
  }
  function renderCharacter() {
    const c = selected(),
      sex = c.gender === 1 ? "Homme" : "Femme",
      poses = c.poses,
      portrait = poses[state.pose] || poses.default;
    renderFieldReference(c, sex);
    $("character-class-name").textContent = c.name;
    $("character-variant").textContent = c.hero
      ? `${c.class_name} · personnage spécial`
      : sex;
    if (portrait) {
      $("character-portrait").src = portraitURL(portrait);
      $("character-portrait").hidden = false;
    } else $("character-portrait").hidden = true;
    $("character-portrait").alt =
      `${c.name}, ${sex.toLowerCase()}, illustration originale : ${labels[state.pose]}`;
    $("portrait-credit").textContent = portrait
      ? "DESSIN ORIGINAL · COULEURS PAR DÉFAUT · EXPORT ×2"
      : "ILLUSTRATION CONSERVÉE DANS LE CLIENT · APERÇU À CAPTURER";
    for (const b of document.querySelectorAll("[data-pose]")) {
      b.disabled = !poses[b.dataset.pose];
      b.setAttribute("aria-pressed", String(b.dataset.pose === state.pose));
    }
    $("character-pose-select").value = state.pose;
    for (const option of $("character-pose-select").options)
      option.disabled = !poses[option.value];
    $("character-body-state").textContent = c.body_available
      ? "Corps d’origine retrouvé"
      : c.body_generated
        ? "Corps généré pour le projet"
        : "Corps propre à retrouver";
    document.querySelector(".facet-body").classList.toggle("is-missing", !c.body_available && !c.body_generated);
    document.querySelector(".facet-body").classList.toggle("is-generated", c.body_generated);
    $("character-body-note").textContent = c.body_available
      ? `Les pièces vectorielles .swf du corps sont regroupées dans l’archive ${c.body_path.split("/").pop()}, retrouvée. La fidélité des mouvements reste à tester.`
      : c.body_generated
        ? `Ce corps a été généré à partir de la référence ci-dessus et des mouvements du jeu. Ce n’est pas le pantin original. Il est jouable en match ; l’original reste recherché.`
      : `À retrouver ou recréer : les pièces vectorielles .swf du corps de ${c.name} (${sex.toLowerCase()}) — tête, torse, bras, jambes et accessoires. Elles forment le pantin animé sur le terrain, regroupé dans une archive .swl. Pour l’instant, le jeu utilise un corps Crâ de secours.`;
    document.querySelector('#character-upload')?.remove();
    if (!c.body_available && window.AssetContributions) {
      const button=AssetContributions.button(c.body_path);button.id='character-upload';
      $('character-body-note').after(button);
    }
    const source = $("character-body-source");
    source.hidden = !c.body_available && !c.body_generated;
    if (!source.hidden) source.href = c.body_path;
    for (const b of document.querySelectorAll("[data-facet]"))
      b.setAttribute("aria-pressed", String(b.dataset.facet === state.facet));
    const facet =
      state.facet === "body"
        ? [
            c.body_available
              ? "Pièces du corps : retrouvées"
              : c.body_generated
                ? "Pièces du corps : générées"
                : "Pièces du corps : manquantes",
            c.body_available
              ? "Le jeu de pièces de ce personnage existe dans les fichiers récupérés. Il faut encore vérifier les animations en match."
              : c.body_generated
                ? "La tête et la tenue ont été générées pour ce projet, sur le squelette et les animations du jeu. Elles ne proviennent pas des fichiers d’Ankama."
              : "À retrouver ou recréer en .swf : les pièces vectorielles du pantin Flash (tête, torse, bras, jambes, accessoires et variantes), utilisées pour animer le personnage sur le terrain et regroupées dans une archive .swl.",
          ]
        : state.facet === "colors"
          ? [
              "Couleurs : à vérifier",
              "Les palettes permettent de jouer. Leur fidélité aux teintes d’origine des classes et des personnages doit encore être confirmée.",
            ]
          : [
              "Illustrations : retrouvées",
              `${Object.keys(c.poses).length} poses exportées ici depuis le client original. Les illustrations et les corps animés sont des ressources distinctes.`,
            ];
    $("character-facet-title").textContent = facet[0];
    $("character-facet-detail").textContent = facet[1];
  }
  function resetCharacter() {
    state.id = "cra-1";
    state.group = "classes";
    state.gender = 1;
    state.pose = "default";
    state.facet = "illustration";
    $("character-found-only").checked = false;
    $("restoration-player-name").value = "Aria";
    renderPicker();
    renderCharacter();
  }
  function setGroup(group) {
    state.group = group;
    const list = choices();
    if (list.length) state.id = list[0].id;
    renderPicker();
    renderCharacter();
  }
  function audioName(track) {
    const name = track.file
      .split("/")
      .pop()
      .replace(/\.mp3$/, "");
    const special = {
      bouton_generique: "Bouton de l’interface",
      bouton_ok_fin_phase_tactique: "Validation des ordres",
      fleche_drop_02: "Déplacement d’une flèche",
      wrong: "Mauvaise réponse",
      reac_bouftous: "Réaction des Bouftous",
      reac_crabes: "Réaction des crabes",
    };
    if (special[name]) return special[name];
    return name
      .replace(/^music_resolution_loop_/, "Résolution · boucle ")
      .replace(/^music_tactic_loop_/, "Tactique · boucle ")
      .replace(/^tuto_loop_/, "Tutoriel · boucle ")
      .replace(/^shortpass_/, "Passe courte ")
      .replace(/^ko_front_run_/, "Chute en course ")
      .replace(/^cutscenes-illustration-/, "Cinématique · ")
      .replaceAll("_", " ");
  }
  function trackRow(track, role, large = false) {
    const row = el("div", null, "archive-track"),
      button = el("button", track.available ? "▷" : "—");
    button.type = "button";
    button.disabled = !track.available;
    button.dataset.audioFile = track.file;
    button.setAttribute(
      "aria-label",
      track.available
        ? `Écouter : ${audioName(track)}`
        : `Fichier manquant : ${audioName(track)}`,
    );
    button.setAttribute("aria-pressed", "false");
    button.onclick = () => playTrack(track, role);
    row.append(button);
    const copy = el("div"),
      title = el("div");
    title.append(
      el("strong", audioName(track)),
      el(
        "small",
        `${role || groups[track.category] || track.category} · ${track.file}`,
      ),
    );
    copy.append(title);
    if (large)
      copy.append(
        el(
          "span",
          track.available ? "Retrouvé" : "À retrouver",
          "asset-state" + (track.available ? "" : " missing"),
        ),
      );
    else
      title.append(
        el(
          "small",
          track.restored_from_video
            ? "Restauré depuis une vidéo"
            : track.available ? "Fichier retrouvé" : "Fichier à retrouver",
        ),
      );
    row.append(copy);
    if ((!track.available || track.restored_from_video) && window.AssetContributions) row.append(AssetContributions.button(track.path));
    return row;
  }
  function renderStadium() {
    const s = inventory.stadiums[state.stadium];
    $("stadium-name").textContent = s.name;
    $("stadium-image").loading = "lazy";
    $("stadium-image").src = assetUrl(s.image);
    $("stadium-image").alt = `Fond tactique original du stade ${s.name}`;
    $("stadium-position").textContent =
      `${state.stadium + 1} / ${inventory.stadiums.length}`;
    $("stadium-zoom").value = 100;
    $("stadium-zoom-value").value = "100 %";
    $("stadium-image").style.transform = "scale(1)";
    for (const b of $("stadium-grid").querySelectorAll("button"))
      b.setAttribute(
        "aria-pressed",
        String(Number(b.dataset.index) === state.stadium),
      );
    const status = $("stadium-asset-status");
    status.replaceChildren();
    for (const [name, found, rebuilt] of [
      ["Fond tactique 2D", s.surface_available],
      ["Texture de la surface", s.surface_available],
      s.geometry_generated
        ? ["Décor 3D", false, true]
        : ["Décor et géométrie 3D d’origine", s.original_geometry_available],
    ]) {
      const line = el("div", null, "stadium-asset-line");
      line.append(
        el("span", name),
        el(
          "strong",
          found ? "Retrouvé" : rebuilt ? "Reconstruit" : "À retrouver",
          "asset-state" + (found ? "" : rebuilt ? " generated" : " missing"),
        ),
      );
      status.append(line);
    }
    if (!s.original_geometry_available && window.AssetContributions) status.append(AssetContributions.button(s.model_path));
    $("stadium-honesty").textContent = s.original_geometry_available
      ? "Le modèle de Cania est retrouvé. Les textures, les animations et les détails restent à comparer à des archives du jeu."
      : s.geometry_generated
        ? "Le décor 3D a été reconstruit pour le projet, d’après les images d’époque de ce stade. Ce n’est pas le modèle d’Ankama, qui reste recherché."
      : "Le fond 2D et sa surface sont retrouvés. En 3D, le jeu réutilise encore la géométrie et les décors de Cania : le décor propre à ce stade reste à restaurer.";
    const unique = [...new Map(s.tracks.map((t) => [t.file, t])).values()];
    $("stadium-music-count").textContent =
      `${unique.filter((t) => t.available).length} / ${unique.length} pistes référencées retrouvées (musiques et ambiance).`;
    $("stadium-help").dataset.volunteer =
      `Archives du stade ${s.name} : décors 3D, textures, musiques et ambiance d’origine`;
    renderStadiumTracks();
  }
  function renderStadiumTracks() {
    const list = $("stadium-track-list");
    list.replaceChildren();
    const tracks = inventory.stadiums[state.stadium].tracks.filter(
      (t) => state.musicKind === "all" || t.role === state.musicKind,
    );
    tracks.forEach((t) => list.append(trackRow(t, t.role)));
    if (!tracks.length)
      list.append(
        el("p", "Aucune piste référencée pour ce filtre.", "workshop-small"),
      );
    for (const b of document.querySelectorAll("[data-music-kind]"))
      b.setAttribute(
        "aria-pressed",
        String(b.dataset.musicKind === state.musicKind),
      );
    syncAudioButtons();
  }
  function changeStadium(index) {
    state.stadium =
      (index + inventory.stadiums.length) % inventory.stadiums.length;
    if (activeTrack?.stadium) audio.pause();
    renderStadium();
  }
  function renderSoundChart() {
    const chart = $("sound-category-chart");
    chart.replaceChildren();
    for (const [category, name] of Object.entries(groups)) {
      const files = inventory.audio.filter((a) => a.category === category),
        found = files.filter((a) => a.available).length;
      const b = el("button", null, "sound-category-button");
      b.type = "button";
      b.dataset.category = category;
      b.setAttribute(
        "aria-pressed",
        String($("sound-category").value === category),
      );
      const top = el("span");
      top.append(el("span", name), el("strong", `${found} / ${files.length}`));
      const bar = el("progress");
      bar.max = files.length || 1;
      bar.value = found;
      bar.setAttribute(
        "aria-label",
        `${name} : ${found} fichiers retrouvés sur ${files.length}`,
      );
      b.append(top, bar);
      b.onclick = () => {
        $("sound-category").value = category;
        renderSounds();
      };
      chart.append(b);
    }
  }
  function renderSounds() {
    const query = $("sound-search").value.toLocaleLowerCase("fr").trim(),
      category = $("sound-category").value,
      availability = $("sound-availability").value;
    const results = inventory.audio.filter(
      (a) =>
        (category === "all" || a.category === category) &&
        (availability === "all" ||
          a.available === (availability === "found")) &&
        `${a.file} ${audioName(a)} ${a.aliases.join(" ")}`
          .toLocaleLowerCase("fr")
          .includes(query),
    );
    const list = $("sound-list");
    list.replaceChildren();
    results.forEach((a) => list.append(trackRow(a, groups[a.category], true)));
    if (!results.length)
      list.append(
        el(
          "p",
          "Aucun son ne correspond à ces filtres. Essayez un nom de fichier ou une autre famille.",
          "workshop-small",
        ),
      );
    $("sound-results").textContent =
      `${results.length} fichier(s) · ${results.filter((a) => a.available).length} retrouvé(s) · ${results.filter((a) => !a.available).length} à retrouver.`;
    for (const b of $("sound-category-chart").querySelectorAll("button"))
      b.setAttribute("aria-pressed", String(b.dataset.category === category));
    syncAudioButtons();
  }
  function syncAudioButtons() {
    for (const b of document.querySelectorAll("[data-audio-file]")) {
      const playing =
        activeTrack?.file === b.dataset.audioFile &&
        !audio.paused &&
        !audio.ended;
      b.setAttribute("aria-pressed", String(playing));
      b.textContent = b.disabled ? "—" : playing ? "Ⅱ" : "▷";
      b.closest(".archive-track").classList.toggle("is-playing", playing);
    }
  }
  function drawWave() {
    cancelAnimationFrame(waveFrame);
    const canvas = $("restoration-waveform"),
      ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.strokeStyle = "#b7cb84";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    if (
      analyser &&
      !audio.paused &&
      !reduced.matches &&
      !document.documentElement.classList.contains("motion-paused")
    ) {
      const values = new Uint8Array(analyser.fftSize);
      analyser.getByteTimeDomainData(values);
      for (let i = 0; i < values.length; i++) {
        const x = (i / (values.length - 1)) * canvas.width,
          y = (values[i] / 255) * canvas.height;
        i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
      }
      ctx.stroke();
      waveFrame = requestAnimationFrame(drawWave);
    } else {
      ctx.moveTo(0, canvas.height / 2);
      ctx.lineTo(canvas.width, canvas.height / 2);
      ctx.stroke();
    }
  }
  async function playTrack(track, role) {
    if (!track.available) return;
    if (!track.path.startsWith("assets/sounds/") || track.path.includes(".."))
      return;
    if (activeTrack?.file === track.file && !audio.paused) {
      audio.pause();
      return;
    }
    audio.pause();
    activeTrack = {
      ...track,
      stadium: ["Tactique", "Résolution", "Ambiance"].includes(role),
    };
    audio.src = assetUrl(track.path);
    $("restoration-now-playing").textContent =
      `${audioName(track)} · ${role || groups[track.category] || "Archive"}`;
    $("restoration-audio-status").textContent =
      activeTrack.restored_from_video
        ? "Chargement de la musique restaurée…"
        : "Chargement du fichier retrouvé…";
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (AudioCtx && !audioContext) {
        audioContext = new AudioCtx();
        analyser = audioContext.createAnalyser();
        analyser.fftSize = 256;
        const source = audioContext.createMediaElementSource(audio);
        source.connect(analyser);
        analyser.connect(audioContext.destination);
      }
      if (audioContext?.state === "suspended") await audioContext.resume();
      await audio.play();
    } catch {
      $("restoration-audio-status").textContent =
        "La lecture n’a pas démarré. Utilisez les commandes du lecteur pour réessayer.";
      syncAudioButtons();
    }
  }
  audio.addEventListener("playing", () => {
    $("restoration-audio-status").textContent =
      activeTrack?.restored_from_video
        ? "Restauré depuis le son d’une vidéo d’époque. Le fichier d’origine reste recherché."
        : "Lecture du fichier retrouvé. Son authenticité reste à comparer aux archives.";
    syncAudioButtons();
    drawWave();
  });
  audio.addEventListener("pause", () => {
    if (activeTrack)
      $("restoration-audio-status").textContent = "Lecture en pause.";
    syncAudioButtons();
    drawWave();
  });
  audio.addEventListener("ended", () => {
    $("restoration-audio-status").textContent =
      "Fin de la piste. Les oreilles sont encore là.";
    syncAudioButtons();
    drawWave();
  });
  audio.addEventListener("error", () => {
    $("restoration-audio-status").textContent =
      "Ce fichier n’est pas lisible ou n’est plus disponible. L’inventaire doit être actualisé.";
    syncAudioButtons();
  });
  reduced.addEventListener("change", drawWave);
  $("motion-toggle")?.addEventListener("click", () => queueMicrotask(drawWave));
  fetch("assets/site/restoration/inventory.json", { cache: "no-store" })
    .then((r) => {
      if (!r.ok) throw Error("inventory");
      return r.json();
    })
    .then((data) => {
      inventory = data;
      Object.assign(labels, data.pose_labels || {});
      $("character-pose-select").replaceChildren(...Object.entries(labels).map(([id, label]) => {
        const option = el("option", label);
        option.value = id;
        return option;
      }));
      const poseIcons = {
        default: 'Ⅰ', winner: '★', versus: '⚔', loser: '↘',
        'winner-default': '✓', 'loser-default': '×', draw: '＝', alternate: 'Ⅱ',
        'action-01': '➶', 'action-04': '⇘', 'action-05': '◉', 'action-06': '✧',
        'action-07': '⟳', 'action-09': '〰', 'action-10': '⇧', 'action-13': '⤴',
        'action-02': '↔', 'action-03': '⇥',
      };
      document.querySelector('.pose-picker').replaceChildren(...Object.entries(labels).map(([id, label]) => {
        const button = el('button', poseIcons[id] || '◇');
        button.type = 'button';
        button.dataset.pose = id;
        button.title = label;
        button.setAttribute('aria-label', label);
        button.setAttribute('aria-pressed', String(id === state.pose));
        return button;
      }));
      const summary = data.summary;
      for (const [gender, id] of [
        [1, "character-bodies-men"],
        [2, "character-bodies-women"],
      ]) {
        $(id).textContent =
          `${data.characters.filter((c) => !c.hero && c.gender === gender && (c.body_available || c.body_generated)).length} / 14`;
      }
      $("inventory-note").textContent =
        `Inventaire du ${new Date(data.inventory_date + "T12:00:00Z").toLocaleDateString("fr-FR")} · Fichiers retrouvés, créations générées, remplacements provisoires et fidélité à vérifier sont distingués.`;
      $("restoration-overview").replaceChildren(
        metric(
          summary.assets_found,
          summary.assets_expected,
          "Total des ressources retrouvées",
          data.asset_groups.map((g) => `${g.label} : ${g.found} / ${g.expected}`).join(" · ") +
            `. ${summary.assets_missing} ressources restent à retrouver. Périmètre recensé des ateliers ; une ressource retrouvée peut rester à améliorer.`,
        ),
        metric(
          data.characters.filter((c) => c.body_available || c.body_generated).length,
          data.characters.length,
          "Personnages modélisés et jouables",
          `Corps d’origine retrouvés : ${data.characters.filter((c) => c.body_available).map((c) => `${c.name} ${c.gender === 1 ? "H" : "F"}`).join(", ")}. ` +
            `Les ${summary.bodies_generated + summary.legends_generated} autres ont été générés pour le projet et ne comptent pas parmi les ressources retrouvées.`,
        ),
        metric(
          summary.geometry_found,
          summary.geometry_expected,
          "Décors 3D originaux retrouvés",
          `${data.stadiums.filter((s) => s.surface_available).length} / ${data.stadiums.length} fonds tactiques retrouvés. ${summary.geometry_generated} autres décors 3D ont été reconstruits pour le projet et sont comptés à part.`,
        ),
        metric(
          summary.audio_found,
          summary.audio_expected,
          "Fichiers audio retrouvés, musiques comprises",
          `Musiques manquantes incluses dans le total, chaque fichier compté une seule fois. ${summary.audio_from_video} musiques ont été restaurées depuis des vidéos d’époque.`,
        ),
      );
      $("pick-classes").onclick = () => setGroup("classes");
      $("pick-heroes").onclick = () => setGroup("heroes");
      document.querySelectorAll("[data-gender]").forEach(
        (b) =>
          (b.onclick = () => {
            state.gender = Number(b.dataset.gender);
            const current = selected();
            state.id =
              inventory.characters.find(
                (c) =>
                  !c.hero &&
                  c.class_id === current.class_id &&
                  c.gender === state.gender,
              )?.id ||
              choices()[0]?.id ||
              state.id;
            trackCharacterInterest(selected());
            renderPicker();
            renderCharacter();
          }),
      );
      $("character-found-only").onchange = () => {
        const list = choices();
        if (list.length && !list.some((c) => c.id === state.id))
          state.id = list[0].id;
        renderPicker();
        renderCharacter();
      };
      document.querySelectorAll("[data-pose]").forEach(
        (b) =>
          (b.onclick = () => {
            state.pose = b.dataset.pose;
            renderCharacter();
          }),
      );
      $("character-pose-select").onchange = (event) => {
        state.pose = event.target.value;
        renderCharacter();
      };
      document.querySelectorAll("[data-facet]").forEach(
        (b) =>
          (b.onclick = () => {
            state.facet = b.dataset.facet;
            renderCharacter();
          }),
      );
      $("character-reset").onclick = resetCharacter;
      $("character-shuffle").onclick = () => {
        const list = choices();
        if (list.length)
          chooseCharacter(list[Math.floor(Math.random() * list.length)].id);
      };
      const roster = $("restoration-roster");
      for (const c of inventory.characters
        .filter((c) => !c.hero && c.gender === 1)
        .slice(0, 6)) {
        const b = el("button");
        b.type = "button";
        b.setAttribute("aria-label", `Explorer ${c.name}`);
        const img = el("img");
        img.src = assetUrl(c.icon);
        img.alt = "";
        img.loading = "lazy";
        b.append(img);
        b.onclick = () => {
          state.group = "classes";
          state.gender = c.gender;
          chooseCharacter(c.id);
        };
        roster.append(b);
      }
      $("show-original").onclick = () => {
        $("character-html").hidden = true;
        $("original-reference").hidden = false;
        $("show-original").setAttribute("aria-pressed", "true");
        $("show-html").setAttribute("aria-pressed", "false");
      };
      $("show-html").onclick = () => {
        $("character-html").hidden = false;
        $("original-reference").hidden = true;
        $("show-original").setAttribute("aria-pressed", "false");
        $("show-html").setAttribute("aria-pressed", "true");
      };
      inventory.stadiums.forEach((s, index) => {
        const b = el("button");
        b.type = "button";
        b.dataset.index = index;
        b.setAttribute("aria-label", `Stade ${s.name}`);
        const img = el("img");
        img.src = assetUrl(s.image);
        img.alt = "";
        img.loading = "lazy";
        img.width = 120;
        img.height = 80;
        b.append(img, el("span", s.name));
        b.onclick = () => changeStadium(index);
        $("stadium-grid").append(b);
      });
      $("stadium-prev").onclick = () => changeStadium(state.stadium - 1);
      $("stadium-next").onclick = () => changeStadium(state.stadium + 1);
      $("stadium-zoom").oninput = () => {
        const v = Number($("stadium-zoom").value);
        $("stadium-image").style.transform = `scale(${v / 100})`;
        $("stadium-zoom-value").value = v + " %";
      };
      document.querySelectorAll("[data-music-kind]").forEach(
        (b) =>
          (b.onclick = () => {
            state.musicKind = b.dataset.musicKind;
            renderStadiumTracks();
          }),
      );
      $("sound-search").addEventListener("input", renderSounds);
      $("sound-category").onchange = renderSounds;
      $("sound-availability").onchange = renderSounds;
      renderPicker();
      renderCharacter();
      renderStadium();
      renderSoundChart();
      renderSounds();
      drawWave();
    })
    .catch((error) => {
      $("inventory-note").textContent =
        "L’inventaire n’a pas pu être chargé. Rechargez la page pour retrouver les ateliers interactifs.";
      console.error("Restoration explorer:", error);
    });
})();
