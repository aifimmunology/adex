# Gallery

This gallery highlights example visualizations and common outputs from ADEX workflows.

<div class="gallery-carousel" aria-label="Gallery carousel">
  <button class="carousel-btn prev" aria-label="Previous slide">&#8249;</button>
  <div class="carousel-track">
    <div class="carousel-slide active">
      <img src="https://via.placeholder.com/900x500?text=ADEX+Volcano+Plot" alt="ADEX volcano plot" />
      <div class="carousel-caption">Volcano plot showing differential expression results.</div>
    </div>
    <div class="carousel-slide">
      <img src="https://via.placeholder.com/900x500?text=ADEX+Heatmap" alt="ADEX heatmap" />
      <div class="carousel-caption">Heatmap of selected genes across experimental conditions.</div>
    </div>
    <div class="carousel-slide">
      <img src="https://via.placeholder.com/900x500?text=ADEX+Pathway+Summary" alt="ADEX pathway summary" />
      <div class="carousel-caption">Pathway summary highlighting enriched biological processes.</div>
    </div>
  </div>
  <button class="carousel-btn next" aria-label="Next slide">&#8250;</button>
</div>

<div class="carousel-dots" aria-label="Carousel dots">
  <button class="dot active" aria-label="Show slide 1"></button>
  <button class="dot" aria-label="Show slide 2"></button>
  <button class="dot" aria-label="Show slide 3"></button>
</div>

<script>
  const slides = document.querySelectorAll('.carousel-slide');
  const dots = document.querySelectorAll('.dot');
  const prevBtn = document.querySelector('.carousel-btn.prev');
  const nextBtn = document.querySelector('.carousel-btn.next');
  let currentIndex = 0;

  function showSlide(index) {
    slides.forEach((slide, i) => {
      slide.classList.toggle('active', i === index);
    });
    dots.forEach((dot, i) => {
      dot.classList.toggle('active', i === index);
    });
  }

  prevBtn.addEventListener('click', () => {
    currentIndex = (currentIndex - 1 + slides.length) % slides.length;
    showSlide(currentIndex);
  });

  nextBtn.addEventListener('click', () => {
    currentIndex = (currentIndex + 1) % slides.length;
    showSlide(currentIndex);
  });

  dots.forEach((dot, i) => {
    dot.addEventListener('click', () => {
      currentIndex = i;
      showSlide(currentIndex);
    });
  });
</script>

## Example outputs

- Differential expression volcano plots
- Heatmaps of selected genes across conditions
- Pathway enrichment summaries
- Cell type and sample-level summaries

## Use cases

- Compare treatment groups
- Inspect latent sample structure
- Review biological signatures across conditions
- Share annotated results with collaborators

