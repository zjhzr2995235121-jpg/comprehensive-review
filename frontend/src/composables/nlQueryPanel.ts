import { ref } from "vue";

/** 管理员浮动 NL 查库面板是否展开 */
export const nlQueryPanelOpen = ref(false);

export function openNlQueryPanel() {
  nlQueryPanelOpen.value = true;
}

export function closeNlQueryPanel() {
  nlQueryPanelOpen.value = false;
}

export function toggleNlQueryPanel() {
  nlQueryPanelOpen.value = !nlQueryPanelOpen.value;
}
