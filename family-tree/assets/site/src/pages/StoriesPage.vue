<script setup lang="ts">
import '../styles/stories.css'
import { computed } from 'vue'
import PageSection from '../components/PageSection.vue'
import StoryPath from '../components/StoryPath.vue'
import { tree } from '../data/tree'
import { t } from '../i18n'
import { docs, docYear, peopleIn } from '../lib/docs'
import { ancestorsOf, fullName } from '../lib/family'
import { focus, focusName, isRoot, scope, treeLink } from '../stores/focus'
import { openDoc } from '../stores/overlays'

const stories = computed(() => {
  const generation = ancestorsOf(focus.value)
  return (
    (tree.stories ?? [])
      .map((story) => ({ ...story, about: story.person ? [story.person] : peopleIn(story.doc) }))
      .filter(({ about }) => (about.length ? about.some((id) => scope.value.has(id)) : isRoot.value))
      .map((story) => ({ ...story, year: story.doc && docs[story.doc] ? docYear(story.doc) : null }))
      // oldest first; the same year by rank
      .sort((a, b) => (a.year ?? 9999) - (b.year ?? 9999) || (a.rank ?? 999) - (b.rank ?? 999))
      .map((story) => ({
        ...story,
        // the text around the name marked [[like this]], which becomes the link
        parts: story.text.split(/\[\[(.+?)\]\]/),
        closest: [...story.about].sort((a, b) => (generation[a] ?? 99) - (generation[b] ?? 99))[0],
      }))
  )
})
</script>

<template>
  <PageSection :title="t.nav.stories">
    <div v-if="stories.length" class="stories">
      <article v-for="story in stories" :key="story.title" class="story">
        <h2>
          <span v-if="story.year" class="year">{{ story.year }}</span><span v-html="story.title" />
        </h2>
        <p>
          <span v-html="story.parts[0]" /><template v-if="story.parts.length > 1"
            ><RouterLink
              v-if="story.closest"
              class="person"
              :to="treeLink(story.closest)"
              :title="t.seeInTree(fullName(story.closest))"
              >{{ story.parts[1] }}</RouterLink
            ><span v-else>{{ story.parts[1] }}</span
            ><span v-html="story.parts[2]"
          /></template>
        </p>
        <blockquote v-if="story.quote" v-html="story.quote" />
        <em v-if="story.deduction" class="ded">{{ story.deduction }}</em>
        <StoryPath v-if="story.closest" :id="story.closest" />
        <button v-if="story.doc && docs[story.doc]" class="lnk" type="button" @click="openDoc(story.doc)">
          {{ t.seeDoc }}
        </button>
      </article>
    </div>
    <p v-else class="empty">{{ t.stNone(focusName) }}</p>
  </PageSection>
</template>
