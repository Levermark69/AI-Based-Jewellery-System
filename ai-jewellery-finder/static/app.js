const state = {
  mode: "image",
  selectedFile: null,
};

const els = {
  statusBadge: document.getElementById("status-badge"),
  tabs: document.querySelectorAll(".tab"),
  imageMode: document.getElementById("image-mode"),
  textMode: document.getElementById("text-mode"),
  catalogMode: document.getElementById("catalog-mode"),
  dropzone: document.getElementById("dropzone"),
  fileInput: document.getElementById("file-input"),
  placeholder: document.getElementById("dropzone-placeholder"),
  previewWrapper: document.getElementById("preview-wrapper"),
  previewImage: document.getElementById("preview-image"),
  clearImageBtn: document.getElementById("clear-image-btn"),
  textQueryInput: document.getElementById("text-query-input"),
  topKSlider: document.getElementById("topk-slider"),
  topKValue: document.getElementById("topk-value"),
  topKControl: document.getElementById("topk-slider")?.closest(".control-item"),
  categoryFilter: document.getElementById("category-filter"),
  metalFilter: document.getElementById("metal-filter"),
  priceFilter: document.getElementById("price-filter"),
  searchActions: document.getElementById("search-actions"),
  searchBtn: document.getElementById("search-btn"),
  resultsSection: document.getElementById("results-section"),
  resultsTitle: document.getElementById("results-title"),
  resultsMeta: document.getElementById("results-meta"),
  resultsGrid: document.getElementById("results-grid"),
  catalogSection: document.getElementById("catalog-section"),
  catalogMeta: document.getElementById("catalog-meta"),
  catalogGrid: document.getElementById("catalog-grid"),
  emptyState: document.getElementById("empty-state"),
  addModal: document.getElementById("add-modal"),
  openAddModalBtn: document.getElementById("open-add-modal-btn"),
  closeAddModalBtn: document.getElementById("close-add-modal-btn"),
  addItemForm: document.getElementById("add-item-form"),
  addStatus: document.getElementById("add-status"),
};

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function formatPrice(amount, currency = "INR") {
  const num = Number(amount || 0);
  const locale = currency === "INR" ? "en-IN" : "en-US";
  return num.toLocaleString(locale, {
    style: "currency",
    currency,
    maximumFractionDigits: 0,
  });
}

async function loadHealthAndFilters() {
  try {
    const res = await fetch("/api/health");
    const data = await res.json();
    const pc = data.pinecone || {};
    const count = pc.namespace_vectors ?? pc.total_vectors ?? 0;

    if (pc.connected) {
      els.statusBadge.textContent = `CLIP Ready · Pinecone (${count} items)`;
      els.statusBadge.className = "status-badge status-ok";
    } else if (count > 0) {
      els.statusBadge.textContent = `CLIP Ready · Vector Store (${count} items)`;
      els.statusBadge.className = "status-badge status-ok";
    } else if (pc.configured) {
      els.statusBadge.textContent = "CLIP Ready · Pinecone Error";
      els.statusBadge.className = "status-badge status-err";
    } else {
      els.statusBadge.textContent = "CLIP Ready · Local Cache (0 items)";
      els.statusBadge.className = "status-badge status-warn";
    }
  } catch {
    els.statusBadge.textContent = "Backend Unreachable";
    els.statusBadge.className = "status-badge status-err";
  }

  try {
    const res = await fetch("/api/catalog/filters");
    const filters = await res.json();
    els.categoryFilter.innerHTML = `<option value="All">All Categories</option>`;
    for (const cat of filters.categories || []) {
      const opt = document.createElement("option");
      opt.value = cat;
      opt.textContent = cat;
      els.categoryFilter.appendChild(opt);
    }

    els.metalFilter.innerHTML = `<option value="All">All Metals</option>`;
    for (const metal of filters.metals || []) {
      const opt = document.createElement("option");
      opt.value = metal;
      opt.textContent = metal;
      els.metalFilter.appendChild(opt);
    }
  } catch {
    // Non-fatal
  }
}

function buildCardHtml(meta, badgeLeft, badgeRight, showFindSimilar = false) {
  const price = formatPrice(meta.price, meta.currency || "INR");
  const sku = escapeHtml(meta.sku || "");
  const name = escapeHtml(meta.name || sku);
  const category = escapeHtml(meta.category || "");
  const metal = escapeHtml(meta.metal || "");
  const gemstone = meta.gemstone && meta.gemstone !== "None" ? escapeHtml(meta.gemstone) : "";
  const description = escapeHtml(meta.description || "");
  const imgUrl = escapeHtml(meta.image_url || "");

  return `
    <div class="result-thumb">
      <img src="${imgUrl}" alt="${name}" loading="lazy" />
      ${badgeLeft ? `<span class="rank-pill">${escapeHtml(badgeLeft)}</span>` : ""}
      ${badgeRight ? `<span class="score-pill">${escapeHtml(badgeRight)}</span>` : ""}
    </div>
    <div class="result-body">
      <h3 class="result-title">${name}</h3>
      <div class="result-sku">SKU: ${sku}</div>
      <div class="result-tags">
        ${category ? `<span class="tag">${category}</span>` : ""}
        ${metal ? `<span class="tag">${metal}</span>` : ""}
        ${gemstone ? `<span class="tag">${gemstone}</span>` : ""}
      </div>
      ${description ? `<p class="result-desc">${description}</p>` : ""}
      <div class="card-actions">
        <div class="result-price">${price}</div>
        ${showFindSimilar ? `<button class="btn btn-small btn-outline find-similar-btn" data-sku="${sku}" type="button">Find Similar</button>` : ""}
      </div>
    </div>
  `;
}

async function loadCatalog() {
  const params = new URLSearchParams();
  if (els.categoryFilter.value !== "All") params.set("category", els.categoryFilter.value);
  if (els.metalFilter.value !== "All") params.set("metal", els.metalFilter.value);
  if (els.priceFilter.value) params.set("max_price", els.priceFilter.value);

  try {
    const res = await fetch(`/api/catalog?${params.toString()}`);
    const data = await res.json();
    els.emptyState.classList.add("hidden");
    els.resultsSection.classList.add("hidden");
    els.catalogSection.classList.remove("hidden");
    els.catalogMeta.textContent = `Showing ${data.total} piece(s) from KISNA Catalogue`;

    const intro = els.catalogMode.querySelector(".catalog-intro");
    if (intro) {
      intro.innerHTML = `Browsing <strong>KISNA Diamond &amp; Gold Jewellery Collection</strong> (${data.total} matching items)`;
    }

    els.catalogGrid.innerHTML = "";
    if (!data.items.length) {
      els.catalogGrid.innerHTML = `<div class="card">No catalogue items match these filters.</div>`;
      return;
    }

    data.items.forEach((item) => {
      const card = document.createElement("article");
      card.className = "result-card";
      card.innerHTML = buildCardHtml(item, item.category, item.metal, true);
      els.catalogGrid.appendChild(card);
    });

    els.catalogGrid.querySelectorAll(".find-similar-btn").forEach((btn) => {
      btn.addEventListener("click", () => searchSimilarSku(btn.dataset.sku));
    });
  } catch (err) {
    els.catalogGrid.innerHTML = `<div class="card">Failed to load catalogue: ${escapeHtml(err.message)}</div>`;
  }
}

async function searchSimilarSku(sku) {
  const topK = Number(els.topKSlider.value);
  const params = new URLSearchParams({ top_k: String(topK) });
  if (els.categoryFilter.value !== "All") params.set("category", els.categoryFilter.value);
  if (els.metalFilter.value !== "All") params.set("metal", els.metalFilter.value);
  if (els.priceFilter.value) params.set("max_price", els.priceFilter.value);

  try {
    const res = await fetch(`/api/search/similar/${encodeURIComponent(sku)}?${params.toString()}`, {
      method: "POST",
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Search failed");
    renderMatches(data, `Top-${data.top_k} Pieces Similar to ${sku}`);
    els.resultsSection.scrollIntoView({ behavior: "smooth" });
  } catch (err) {
    alert(err.message || "Could not find similar items.");
  }
}

function setMode(mode) {
  state.mode = mode;
  els.tabs.forEach((t) => t.classList.toggle("active", t.dataset.mode === mode));
  els.imageMode.classList.toggle("hidden", mode !== "image");
  els.textMode.classList.toggle("hidden", mode !== "text");
  els.catalogMode.classList.toggle("hidden", mode !== "catalog");

  const isCatalog = mode === "catalog";
  els.searchActions.classList.toggle("hidden", isCatalog);
  if (els.topKControl) els.topKControl.classList.toggle("hidden", isCatalog);

  if (isCatalog) {
    loadCatalog();
  } else {
    els.catalogSection.classList.add("hidden");
  }
}

els.tabs.forEach((tab) => {
  tab.addEventListener("click", () => setMode(tab.dataset.mode));
});

[els.categoryFilter, els.metalFilter, els.priceFilter].forEach((control) => {
  control.addEventListener("change", () => {
    if (state.mode === "catalog") {
      loadCatalog();
    }
  });
});

els.topKSlider.addEventListener("input", () => {
  els.topKValue.textContent = els.topKSlider.value;
});

function setSelectedFile(file) {
  if (!file) return;
  state.selectedFile = file;
  const url = URL.createObjectURL(file);
  els.previewImage.src = url;
  els.placeholder.classList.add("hidden");
  els.previewWrapper.classList.remove("hidden");
}

els.dropzone.addEventListener("click", (e) => {
  if (e.target === els.clearImageBtn) return;
  els.fileInput.click();
});

els.fileInput.addEventListener("change", () => {
  if (els.fileInput.files?.[0]) {
    setSelectedFile(els.fileInput.files[0]);
  }
});

els.dropzone.addEventListener("dragover", (e) => {
  e.preventDefault();
  els.dropzone.classList.add("dragover");
});

els.dropzone.addEventListener("dragleave", () => {
  els.dropzone.classList.remove("dragover");
});

els.dropzone.addEventListener("drop", (e) => {
  e.preventDefault();
  els.dropzone.classList.remove("dragover");
  if (e.dataTransfer.files?.[0]) {
    setSelectedFile(e.dataTransfer.files[0]);
  }
});

els.clearImageBtn.addEventListener("click", (e) => {
  e.stopPropagation();
  state.selectedFile = null;
  els.fileInput.value = "";
  els.previewWrapper.classList.add("hidden");
  els.placeholder.classList.remove("hidden");
});

function renderMatches(data, customTitle = null) {
  els.emptyState.classList.add("hidden");
  els.catalogSection.classList.add("hidden");
  els.resultsSection.classList.remove("hidden");
  els.resultsTitle.textContent = customTitle || `Top-${data.top_k} Similar Jewellery`;

  const catInfo = data.applied_category
    ? ` · Strict Type: ${data.applied_category}`
    : data.detected_category
      ? ` · Detected: ${data.detected_category}`
      : "";
  els.resultsMeta.textContent = `${data.total_matches} match(es) (0%–100% calibrated)${catInfo}`;
  els.resultsGrid.innerHTML = "";

  if (!data.matches.length) {
    const emptyMsg =
      data.message ||
      "No accurate matching jewellery found in KISNA's catalogue. Try another photo or relax filters.";
    els.resultsGrid.innerHTML = `<div class="card">${escapeHtml(emptyMsg)}</div>`;
    return;
  }

  data.matches.forEach((match, idx) => {
    const meta = match.metadata || {};
    const pct = Math.max(0, Math.min(100, Number(match.match_percent ?? 0))).toFixed(1);
    const card = document.createElement("article");
    card.className = "result-card";
    card.innerHTML = buildCardHtml(meta, `#${idx + 1}`, `${pct}% Match`, false);
    els.resultsGrid.appendChild(card);
  });
}

els.searchBtn.addEventListener("click", async () => {
  const topK = Number(els.topKSlider.value);
  const category = els.categoryFilter.value;
  const metal = els.metalFilter.value;
  const maxPrice = els.priceFilter.value ? Number(els.priceFilter.value) : null;

  els.searchBtn.disabled = true;
  els.searchBtn.textContent = "Searching Vector Database…";

  try {
    let response;
    if (state.mode === "image") {
      if (!state.selectedFile) {
        alert("Please upload a jewellery image first.");
        return;
      }
      const formData = new FormData();
      formData.append("file", state.selectedFile);
      formData.append("top_k", String(topK));
      if (category !== "All") formData.append("category", category);
      if (metal !== "All") formData.append("metal", metal);
      if (maxPrice) formData.append("max_price", String(maxPrice));

      response = await fetch("/api/search/image", { method: "POST", body: formData });
    } else {
      const query = els.textQueryInput.value.trim();
      if (query.length < 2) {
        alert("Please enter a jewellery description.");
        return;
      }
      response = await fetch("/api/search/text", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          query,
          top_k: topK,
          category: category !== "All" ? category : null,
          metal: metal !== "All" ? metal : null,
          max_price: maxPrice,
        }),
      });
    }

    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "Search failed");
    }
    renderMatches(data);
  } catch (err) {
    alert(err.message || "Search failed.");
  } finally {
    els.searchBtn.disabled = false;
    els.searchBtn.textContent = "Find Similar Jewellery";
  }
});

els.openAddModalBtn.addEventListener("click", () => {
  els.addStatus.textContent = "";
  els.addModal.classList.remove("hidden");
});

els.closeAddModalBtn.addEventListener("click", () => {
  els.addModal.classList.add("hidden");
});

els.addItemForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  els.addStatus.textContent = "Embedding with CLIP & indexing in vector database…";
  const formData = new FormData(els.addItemForm);

  try {
    const res = await fetch("/api/catalog/add", { method: "POST", body: formData });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Failed to add item");
    els.addStatus.textContent = `Indexed ${data.item.sku}!`;
    els.addItemForm.reset();
    await loadHealthAndFilters();
    if (state.mode === "catalog") {
      await loadCatalog();
    }
  } catch (err) {
    els.addStatus.textContent = `Error: ${err.message}`;
  }
});

loadHealthAndFilters();
