import { Component, HostListener, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { PageMetaService } from './page-meta.service';

interface GalleryImage {
  src: string;
  title: string;
  description: string;
}

@Component({
  selector: 'cr-gallery',
  imports: [RouterLink],
  styleUrl: './gallery.component.scss',
  template: `
    <main class="gallery-page">
      <section class="gallery-hero">
        <div class="hero-inner">
          <p class="eyebrow">LIFE AT CRAC COMPUTER</p>
          <h1>Learning in every frame.</h1>
          <p>Explore a collection of sample illustrations celebrating computer learning, creativity, and collaboration.</p>
          <a class="gallery-cta" routerLink="/admissions">Start your learning journey <span aria-hidden="true">→</span></a>
        </div>
        <span class="hero-orbit orbit-one" aria-hidden="true"></span>
        <span class="hero-orbit orbit-two" aria-hidden="true"></span>
      </section>

      <section class="gallery-content" aria-labelledby="gallery-heading">
        <div class="section-heading">
          <div>
            <p class="eyebrow section-eyebrow">THE GALLERY</p>
            <h2 id="gallery-heading">Ideas, skills, and inspiration</h2>
          </div>
          <p class="image-count">{{ images.length }} sample illustrations</p>
        </div>

        <div class="carousel">
          <button class="carousel-arrow previous" type="button" aria-label="Previous image" (click)="move(-1)">‹</button>
          <button class="carousel-feature" type="button" (click)="open(activeIndex)" [attr.aria-label]="'Zoom: ' + currentImage.title">
            <img [src]="currentImage.src" [alt]="currentImage.description" />
            <span class="feature-caption"><strong>{{ currentImage.title }}</strong><small>Click to view full size</small></span>
            <span class="zoom-hint" aria-hidden="true">⌕</span>
          </button>
          <button class="carousel-arrow next" type="button" aria-label="Next image" (click)="move(1)">›</button>
        </div>
        <div class="carousel-dots" aria-label="Choose gallery image">
          @for (image of images; track image.src; let i = $index) {
            <button type="button" [class.selected]="i === activeIndex" [attr.aria-label]="'Show ' + image.title" [attr.aria-current]="i === activeIndex ? 'true' : null" (click)="activeIndex = i"></button>
          }
        </div>

        <div class="gallery-grid">
          @for (image of images; track image.src; let i = $index) {
            <button class="gallery-card" type="button" (click)="open(i)" [attr.aria-label]="'View full size: ' + image.title">
              <span class="gallery-image"><img [src]="image.src" [alt]="image.description" loading="lazy" /><span class="card-zoom" aria-hidden="true">⌕</span></span>
              <span class="card-caption"><strong>{{ image.title }}</strong><small>{{ image.description }}</small></span>
            </button>
          }
        </div>
      </section>

      @if (viewerOpen) {
        <div class="lightbox" role="dialog" aria-modal="true" [attr.aria-label]="'Image viewer: ' + currentImage.title" tabindex="0" (click)="closeOnBackdrop($event)">
          <button type="button" class="lightbox-close" aria-label="Close image viewer" (click)="close()">×</button>
          <button type="button" class="lightbox-arrow previous" aria-label="Previous image" (click)="move(-1)">‹</button>
          <figure>
            <img [src]="currentImage.src" [alt]="currentImage.description" />
            <figcaption><strong>{{ currentImage.title }}</strong><span>{{ currentImage.description }}</span></figcaption>
          </figure>
          <button type="button" class="lightbox-arrow next" aria-label="Next image" (click)="move(1)">›</button>
          <p class="viewer-position">{{ activeIndex + 1 }} / {{ images.length }} · Use arrow keys to browse</p>
        </div>
      }
    </main>
  `,
})
export class GalleryComponent {
  private readonly pageMeta = inject(PageMetaService);

  readonly images: GalleryImage[] = [
    { src: '/assets/gallery/computer-learning.svg', title: 'Computer Learning', description: 'A learner explores a computer lesson.' },
    { src: '/assets/gallery/collaborative-learning.svg', title: 'Learning Together', description: 'Learners collaborate around a shared project.' },
    { src: '/assets/gallery/digital-projects.svg', title: 'Digital Projects', description: 'A colorful workspace for creating digital projects.' },
    { src: '/assets/gallery/coding-workshop.svg', title: 'Coding Workshop', description: 'A coding class works through a programming exercise.' },
    { src: '/assets/gallery/creative-skills.svg', title: 'Creative Skills', description: 'A student practices design and creative computer skills.' },
    { src: '/assets/gallery/learning-milestone.svg', title: 'Learning Milestone', description: 'A learner celebrates progress in a digital skills course.' },
  ];

  activeIndex = 0;
  viewerOpen = false;

  constructor() {
    this.pageMeta.update(
      'Gallery',
      'Explore sample illustrations about computer learning, digital skills, and collaboration at CRAC COMPUTER.',
    );
  }

  get currentImage(): GalleryImage {
    return this.images[this.activeIndex];
  }

  move(direction: number): void {
    this.activeIndex = (this.activeIndex + direction + this.images.length) % this.images.length;
  }

  open(index: number): void {
    this.activeIndex = index;
    this.viewerOpen = true;
  }

  close(): void {
    this.viewerOpen = false;
  }

  closeOnBackdrop(event: MouseEvent): void {
    if (event.target === event.currentTarget) {
      this.close();
    }
  }

  @HostListener('document:keydown', ['$event'])
  handleViewerKeys(event: KeyboardEvent): void {
    if (!this.viewerOpen) {
      return;
    }
    if (event.key === 'Escape') {
      this.close();
    } else if (event.key === 'ArrowRight') {
      event.preventDefault();
      this.move(1);
    } else if (event.key === 'ArrowLeft') {
      event.preventDefault();
      this.move(-1);
    }
  }
}
