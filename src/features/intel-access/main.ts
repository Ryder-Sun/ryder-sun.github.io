import { createApp } from "vue";
import "../../assets/styles/index.scss";
import IntelAccess from "./IntelAccess.vue";
import GuestAccess from "./GuestAccess.vue";

createApp(location.pathname === "/intel-invites" ? IntelAccess : GuestAccess).mount("#app");
