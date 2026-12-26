// SPDX-License-Identifier: MIT
// Placa virtual do KDE. A Realtek e o fone permanecem no perfil Pro Audio.
#include <errno.h>
#include <signal.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <pipewire/impl.h>
#include <spa/monitor/utils.h>
#include <spa/param/profile.h>
#include <spa/pod/parser.h>
#include <spa/pod/filter.h>
#include "rotas.h"

enum { PROCESSADO = 1, VERDE, ROSA, DUPLO, TOTAL };
static const struct {
    const char *name, *description, *module, *args;
} modes[] = {
    [PROCESSADO] = {"som31", "3.1 — Música e Cinema", "libpipewire-module-filter-chain", processed},
    [VERDE] = {"estereo-verde", "Estéreo — verde traseiro", "libpipewire-module-filter-chain", verde},
    [ROSA] = {"estereo-rosa", "Estéreo — rosa traseiro", "libpipewire-module-filter-chain", rosa},
    [DUPLO] = {"estereo-duplo", "Estéreo — rosa + verde", "libpipewire-module-filter-chain", duplo}
};
static const struct spa_dict_item properties[] = {
    { "media.class", "Audio/Device" }, { "device.name", "som31.placa" },
    { "device.description", "Caixa de som" }, { "device.nick", "Caixa de som" },
    { "device.icon-name", "audio-speakers" }, { "device.api", "som31" },
    { "object.path", "som31:caixas" }
};
static const struct spa_dict card = SPA_DICT_INIT_ARRAY(properties);

struct controller {
    struct spa_device dev;
    struct spa_hook_list hooks;
    struct spa_param_info params[2];
    struct pw_main_loop *main;
    struct pw_context *context;
    struct pw_impl_module *route[TOTAL];
    struct spa_hook core_hook, proxy_hook, route_hook[TOTAL];
    struct spa_source *change, *retire, *initial;
    uint32_t device_id;
    int active, pending, error;
    bool save, pending_save;
};

static void announce(struct controller *c, bool first) {
    struct spa_device_info info = SPA_DEVICE_INFO_INIT();
    info.change_mask = SPA_DEVICE_CHANGE_MASK_PARAMS;
    if (first) info.change_mask |= SPA_DEVICE_CHANGE_MASK_PROPS | SPA_DEVICE_CHANGE_MASK_FLAGS;
    else c->params[1].flags ^= SPA_PARAM_INFO_SERIAL;
    info.props = &card;
    info.params = c->params;
    info.n_params = 2;
    spa_device_emit_info(&c->hooks, &info);
}

static int listen_card(void *data, struct spa_hook *listener, const struct spa_device_events *events, void *user) {
    struct controller *c = data;
    struct spa_hook_list saved;
    spa_hook_list_isolate(&c->hooks, &saved, listener, events, user);
    announce(c, true);
    spa_hook_list_join(&c->hooks, &saved);
    return 0;
}

static int sync_card(void *data, int seq) {
    struct controller *c = data;
    spa_device_emit_result(&c->hooks, seq, 0, 0, NULL);
    return 0;
}

static int enumerate(void *data, int seq, uint32_t id, uint32_t start, uint32_t max, const struct spa_pod *filter) {
    struct controller *c = data;
    if (id != SPA_PARAM_EnumProfile && id != SPA_PARAM_Profile) return -ENOENT;
    bool current = id == SPA_PARAM_Profile;
    if (current && !c->active) return 0;
    for (uint32_t i = start; i < (current ? 1u : TOTAL-1u) && max; i++) {
        int m = current ? c->active : (int)i+1;
        uint8_t buf[2048];
        struct spa_pod_builder b = SPA_POD_BUILDER_INIT(buf, sizeof buf);
        struct spa_pod_frame obj, classes;
        struct spa_result_device_params out = { .id = id, .index = i, .next = i+1 };
        uint32_t sink = 0;
        spa_pod_builder_push_object(&b, &obj, SPA_TYPE_OBJECT_ParamProfile, id);
        spa_pod_builder_add(&b,
            SPA_PARAM_PROFILE_index, SPA_POD_Int(m),
            SPA_PARAM_PROFILE_name, SPA_POD_String(modes[m].name),
            SPA_PARAM_PROFILE_description, SPA_POD_String(modes[m].description),
            SPA_PARAM_PROFILE_priority, SPA_POD_Int(200-m*10),
            SPA_PARAM_PROFILE_available, SPA_POD_Id(SPA_PARAM_AVAILABILITY_yes), 0);
        spa_pod_builder_prop(&b, SPA_PARAM_PROFILE_classes, 0);
        spa_pod_builder_push_struct(&b, &classes);
        spa_pod_builder_int(&b, 1);
        spa_pod_builder_add_struct(&b, SPA_POD_String("Audio/Sink"), SPA_POD_Int(1),
            SPA_POD_String("card.profile.devices"), SPA_POD_Array(sizeof sink, SPA_TYPE_Int, 1, &sink));
        spa_pod_builder_pop(&b, &classes);
        if (current) spa_pod_builder_add(&b, SPA_PARAM_PROFILE_save, SPA_POD_Bool(c->save), 0);
        struct spa_pod *p = spa_pod_builder_pop(&b, &obj);
        if (!p || spa_pod_filter(&b, &out.param, p, filter) < 0) continue;
        spa_device_emit_result(&c->hooks, seq, 0, SPA_RESULT_TYPE_DEVICE_PARAMS, &out);
        max--;
    }
    return 0;
}

static void schedule(struct controller *c) {
    if (c->device_id != SPA_ID_INVALID)
        pw_loop_signal_event(pw_main_loop_get_loop(c->main), c->change);
}
static int set_param(void *data, uint32_t id, uint32_t flags, const struct spa_pod *param) {
    struct controller *c = data;
    int32_t index = -1;
    bool save = false;
    (void)flags;
    if (id != SPA_PARAM_Profile) return -ENOENT;
    if (!param || spa_pod_parse_object(param, SPA_TYPE_OBJECT_ParamProfile, NULL,
            SPA_PARAM_PROFILE_index, SPA_POD_Int(&index),
            SPA_PARAM_PROFILE_save, SPA_POD_OPT_Bool(&save)) < 0 ||
            (index < PROCESSADO || index >= TOTAL)) return -EINVAL;
    c->pending = index;
    c->pending_save = save;
    schedule(c);
    return 0;
}
static const struct spa_device_methods methods = {
    .version = SPA_VERSION_DEVICE_METHODS, .add_listener = listen_card, .sync = sync_card,
    .enum_params = enumerate, .set_param = set_param
};

static void fail(struct controller *c, const char *message) {
    fprintf(stderr, "Caixa de som — %s\n", message);
    c->error = 1;
    pw_main_loop_quit(c->main);
}
// O último byte do painel fica fora dos parâmetros e dos medidores do filtro.
static void mark_panel(int mode) {
    const char *path = getenv("SOM31_PANEL");
    if (!path) return;
    int fd = open(path, O_WRONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) return;
    struct stat st;
    uint8_t value = mode - 1;
    if (!fstat(fd, &st) && st.st_uid == getuid() && S_ISREG(st.st_mode) &&
            st.st_size == 4096 && pwrite(fd, &value, 1, 4095) != 1) perror("Painel");
    close(fd);
}
static void lost_route(void *data) {
    struct controller *c = data;
    // O módulo já está sendo destruído. O serviço vai refazer todas as conexões.
    for (int m=1; m<TOTAL; m++) c->route[m] = NULL;
    fail(c, "saída removida inesperadamente");
}
static const struct pw_impl_module_events module_events = {
    .version = PW_VERSION_IMPL_MODULE_EVENTS, .destroy = lost_route
};
static void remove_route(struct controller *c, int m) {
    if (!c->route[m]) return;
    spa_hook_remove(&c->route_hook[m]);
    pw_impl_module_destroy(c->route[m]);
    c->route[m] = NULL;
}
static void retire(void *data, uint64_t count) {
    struct controller *c = data;
    (void)count;
    for (int m=1; m<TOTAL; m++) if (m != c->active) remove_route(c, m);
}
static void later(struct controller *c, struct spa_source *timer, long ms) {
    struct timespec delay = { .tv_nsec = ms * 1000000 };
    pw_loop_update_timer(pw_main_loop_get_loop(c->main), timer, &delay, NULL, false);
}
static void switch_route(void *data, uint64_t count) {
    struct controller *c = data;
    int next = c->pending;
    (void)count;
    if (c->active == next && !c->pending_save) return;
    if (!c->route[next]) {
        char args[8192];
        int size = snprintf(args, sizeof args, modes[next].args, c->device_id);
        if (size < 0 || (size_t)size >= sizeof args) return fail(c, "rota inválida");
        c->route[next] = pw_context_load_module(c->context, modes[next].module, args, NULL);
        if (!c->route[next]) {
            if (!c->active) return fail(c, strerror(errno));
            perror("Falha ao trocar o perfil");
            c->pending = c->active;
            announce(c, false);
            return;
        }
        pw_impl_module_add_listener(c->route[next], &c->route_hook[next], &module_events, c);
    }
    // Publicar o novo perfil antes de retirar o anterior evita que a música vá para o fone.
    if (c->active && c->active != next) later(c, c->retire, 75);
    c->active = next;
    c->save = c->pending_save;
    c->pending_save = false;
    mark_panel(next);
    announce(c, false);
    fprintf(stderr, "Perfil ativo — %s\n", modes[next].description);
}
static void initial(void *data, uint64_t count) {
    struct controller *c = data;
    if (!c->active) switch_route(c, count);
}
static void bound(void *data, uint32_t id) {
    struct controller *c = data;
    c->device_id = id;
    // Primeiro deixar o WirePlumber recuperar a escolha do KDE.
    later(c, c->initial, 250);
}
static const struct pw_proxy_events proxy_events = { .version = PW_VERSION_PROXY_EVENTS, .bound = bound };
static void core_error(void *data, uint32_t id, int seq, int res, const char *msg) {
    (void)seq;
    if (id == PW_ID_CORE || res == -EPIPE) fail(data, msg);
    else fprintf(stderr, "PipeWire %u (%d) %s\n", id, res, msg);
}
static const struct pw_core_events core_events = { .version = PW_VERSION_CORE_EVENTS, .error = core_error };
static void stop(void *data, int sig) {
    (void)sig;
    pw_main_loop_quit(((struct controller *)data)->main);
}
int main(int argc, char **argv) {
    struct controller c = { .active = 0, .pending = PROCESSADO, .device_id = SPA_ID_INVALID };
    pw_init(&argc, &argv);
    c.main = pw_main_loop_new(NULL);
    if (!c.main) return 1;
    struct pw_loop *loop = pw_main_loop_get_loop(c.main);
    pw_loop_add_signal(loop, SIGINT, stop, &c);
    pw_loop_add_signal(loop, SIGTERM, stop, &c);
    c.change = pw_loop_add_event(loop, switch_route, &c);
    c.retire = pw_loop_add_timer(loop, retire, &c);
    c.initial = pw_loop_add_timer(loop, initial, &c);
    c.context = pw_context_new(loop, NULL, 0);
    if (!c.context || !c.change || !c.retire || !c.initial) return 1;
    struct pw_core *core = pw_context_connect(c.context, NULL, 0);
    if (!core) { perror("PipeWire"); return 1; }
    pw_core_add_listener(core, &c.core_hook, &core_events, &c);
    c.dev.iface = SPA_INTERFACE_INIT(SPA_TYPE_INTERFACE_Device, SPA_VERSION_DEVICE, &methods, &c);
    spa_hook_list_init(&c.hooks);
    c.params[0] = SPA_PARAM_INFO(SPA_PARAM_EnumProfile, SPA_PARAM_INFO_READ);
    c.params[1] = SPA_PARAM_INFO(SPA_PARAM_Profile, SPA_PARAM_INFO_READWRITE);
    struct pw_proxy *proxy = pw_core_export(core, SPA_TYPE_INTERFACE_Device, &card, &c.dev, 0);
    if (!proxy) { perror("Placa virtual"); return 1; }
    pw_proxy_add_listener(proxy, &c.proxy_hook, &proxy_events, &c);
    pw_main_loop_run(c.main);
    for (int m=1; m<TOTAL; m++) remove_route(&c, m);
    pw_proxy_destroy(proxy);
    pw_core_disconnect(core);
    pw_context_destroy(c.context);
    pw_main_loop_destroy(c.main);
    pw_deinit();
    return c.error;
}
