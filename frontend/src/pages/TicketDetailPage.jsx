import React, { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { useAuth, API } from "@/App";
import axios from "axios";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  ArrowLeft,
  Send,
  Loader2,
  User,
  Calendar,
  Clock,
  Hash,
  MessageSquare,
  History,
  Edit2,
  Save,
  X,
  Building2,
  Mail
} from "lucide-react";
import { toast } from "sonner";

const STATUSES = ["Nuevo", "En Proceso", "Pendiente", "Resuelto", "Cerrado"];
const PRIORITIES = ["Crítica", "Alta", "Media", "Baja"];
const CATEGORIES = [
  "Incidencia",
  "Solicitud de servicio",
  "Incidencia crítica",
  "Solicitud de acceso",
  "Cambio",
  "Problema",
  "Alta / Baja / Movimiento",
  "Mantenimiento preventivo",
  "Otro"
];

const TicketDetailPage = () => {
  const { id } = useParams();
  const { user, token, isAdmin } = useAuth();
  const navigate = useNavigate();
  const [ticket, setTicket] = useState(null);
  const [sistemasUsers, setSistemasUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [editing, setEditing] = useState(false);
  const [newComment, setNewComment] = useState("");
  const [sendingComment, setSendingComment] = useState(false);
  const [editData, setEditData] = useState({});

  // Check if user is from Sistemas department
  const isSistemas = user?.department === "Sistemas" || isAdmin;
  const isTicketOwner = ticket?.created_by?.id === user?.id;

  useEffect(() => {
    fetchTicket();
    if (isSistemas) fetchSistemasUsers();
  }, [id]);

  const fetchTicket = async () => {
    try {
      const response = await axios.get(`${API}/tickets/${id}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setTicket(response.data);
      setEditData(response.data);
    } catch (error) {
      toast.error("Error al cargar ticket");
      navigate("/tickets");
    } finally {
      setLoading(false);
    }
  };

  const fetchSistemasUsers = async () => {
    try {
      const response = await axios.get(`${API}/users/sistemas`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setSistemasUsers(response.data);
    } catch (error) {
      console.error("Error fetching sistemas users");
    }
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      const payload = {};
      if (editData.title !== ticket.title) payload.title = editData.title;
      if (editData.category !== ticket.category) payload.category = editData.category;
      if (editData.description !== ticket.description) payload.description = editData.description;
      if (editData.status !== ticket.status) payload.status = editData.status;
      if (editData.priority !== ticket.priority && isAdmin) payload.priority = editData.priority;
      if (editData.assigned_to !== ticket.assigned_to?.id) {
        payload.assigned_to = editData.assigned_to || "";
      }

      if (Object.keys(payload).length === 0) {
        setEditing(false);
        return;
      }

      await axios.put(`${API}/tickets/${id}`, payload, {
        headers: { Authorization: `Bearer ${token}` }
      });

      toast.success("Ticket actualizado");
      fetchTicket();
      setEditing(false);
    } catch (error) {
      toast.error("Error al actualizar ticket");
    } finally {
      setSaving(false);
    }
  };

  const handleAddComment = async (e) => {
    e.preventDefault();
    if (!newComment.trim()) return;

    setSendingComment(true);
    try {
      await axios.post(
        `${API}/tickets/${id}/comments`,
        { content: newComment },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      toast.success("Comentario agregado");
      setNewComment("");
      fetchTicket();
    } catch (error) {
      toast.error("Error al agregar comentario");
    } finally {
      setSendingComment(false);
    }
  };

  const getStatusBadgeClass = (status) => {
    const classes = {
      "Nuevo": "status-nuevo",
      "En Proceso": "status-en-proceso",
      "Pendiente": "status-pendiente",
      "Resuelto": "status-resuelto",
      "Cerrado": "status-cerrado"
    };
    return classes[status] || "";
  };

  const getPriorityBadgeClass = (priority) => {
    const classes = {
      "Crítica": "priority-critica",
      "Alta": "priority-alta",
      "Media": "priority-media",
      "Baja": "priority-baja"
    };
    return classes[priority] || "";
  };

  const formatDate = (dateStr) => {
    return new Date(dateStr).toLocaleDateString("es-MX", {
      day: "2-digit",
      month: "long",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit"
    });
  };

  const getInitials = (name) => {
    return name
      .split(" ")
      .map((n) => n[0])
      .join("")
      .toUpperCase()
      .slice(0, 2);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-[#0F67B1]"></div>
      </div>
    );
  }

  if (!ticket) return null;

  // Only show edit button if user is Sistemas or is the ticket owner
  const canEdit = isSistemas || isTicketOwner;

  return (
    <div className="max-w-6xl mx-auto space-y-6 animate-fade-in" data-testid="ticket-detail-page">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" onClick={() => navigate(-1)} data-testid="back-btn">
            <ArrowLeft className="h-5 w-5" />
          </Button>
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-bold text-slate-900 font-['Chivo']">
                {ticket.ticket_number}
              </h1>
              <Badge variant="outline" className={`${getStatusBadgeClass(ticket.status)} border`}>
                {ticket.status}
              </Badge>
              <Badge variant="outline" className={`${getPriorityBadgeClass(ticket.priority)} border`}>
                {ticket.priority}
              </Badge>
            </div>
            <p className="text-slate-500 mt-1">{ticket.title}</p>
          </div>
        </div>
        
        {!editing && canEdit ? (
          <Button
            onClick={() => setEditing(true)}
            variant="outline"
            data-testid="edit-ticket-btn"
          >
            <Edit2 className="h-4 w-4 mr-2" />
            Editar
          </Button>
        ) : (
          <div className="flex gap-2">
            <Button
              onClick={() => {
                setEditing(false);
                setEditData(ticket);
              }}
              variant="outline"
              data-testid="cancel-edit-btn"
            >
              <X className="h-4 w-4 mr-2" />
              Cancelar
            </Button>
            <Button
              onClick={handleSave}
              className="bg-[#0F67B1] hover:bg-[#0d5a9c]"
              disabled={saving}
              data-testid="save-ticket-btn"
            >
              {saving ? (
                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
              ) : (
                <Save className="h-4 w-4 mr-2" />
              )}
              Guardar
            </Button>
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Main Content */}
        <div className="lg:col-span-2 space-y-6">
          {/* Ticket Details */}
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Detalles del Ticket</CardTitle>
            </CardHeader>
            <CardContent className="space-y-5">
              {editing ? (
                <>
                  <div className="space-y-2">
                    <Label>Título</Label>
                    <Input
                      value={editData.title}
                      onChange={(e) => setEditData({ ...editData, title: e.target.value })}
                      data-testid="edit-title-input"
                    />
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label>Categoría</Label>
                      <Select
                        value={editData.category}
                        onValueChange={(value) => setEditData({ ...editData, category: value })}
                      >
                        <SelectTrigger data-testid="edit-category-select">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          {CATEGORIES.map((cat) => (
                            <SelectItem key={cat} value={cat}>{cat}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>

                    {/* Estado - Solo visible para Sistemas */}
                    {isSistemas && (
                      <div className="space-y-2">
                        <Label>Estado <span className="text-xs text-blue-600">(Solo Sistemas)</span></Label>
                        <Select
                          value={editData.status}
                          onValueChange={(value) => setEditData({ ...editData, status: value })}
                        >
                          <SelectTrigger data-testid="edit-status-select">
                            <SelectValue />
                          </SelectTrigger>
                          <SelectContent>
                            {STATUSES.map((s) => (
                              <SelectItem key={s} value={s}>{s}</SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      </div>
                    )}
                  </div>

                  {/* Prioridad y Asignación - Solo para Sistemas */}
                  {isSistemas && (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div className="space-y-2">
                        <Label>Prioridad <span className="text-xs text-blue-600">(Solo Sistemas)</span></Label>
                        <Select
                          value={editData.priority}
                          onValueChange={(value) => setEditData({ ...editData, priority: value })}
                        >
                          <SelectTrigger data-testid="edit-priority-select">
                            <SelectValue />
                          </SelectTrigger>
                          <SelectContent>
                            {PRIORITIES.map((p) => (
                              <SelectItem key={p} value={p}>{p}</SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      </div>

                      <div className="space-y-2">
                        <Label>Asignar a <span className="text-xs text-blue-600">(Solo personal de Sistemas)</span></Label>
                        <Select
                          value={editData.assigned_to || ""}
                          onValueChange={(value) => setEditData({ ...editData, assigned_to: value })}
                        >
                          <SelectTrigger data-testid="edit-assign-select">
                            <SelectValue placeholder="Sin asignar" />
                          </SelectTrigger>
                          <SelectContent>
                            <SelectItem value="">Sin asignar</SelectItem>
                            {sistemasUsers.map((u) => (
                              <SelectItem key={u.id} value={u.id}>
                                {u.name}
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      </div>
                    </div>
                  )}

                  <div className="space-y-2">
                    <Label>Descripción</Label>
                    <Textarea
                      value={editData.description}
                      onChange={(e) => setEditData({ ...editData, description: e.target.value })}
                      className="min-h-[150px]"
                      data-testid="edit-description-input"
                    />
                  </div>
                </>
              ) : (
                <>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <div>
                      <p className="text-xs text-slate-500">Categoría</p>
                      <p className="font-medium">{ticket.category}</p>
                    </div>
                    <div>
                      <p className="text-xs text-slate-500">Prioridad</p>
                      <Badge variant="outline" className={`${getPriorityBadgeClass(ticket.priority)} border mt-1`}>
                        {ticket.priority}
                      </Badge>
                    </div>
                    <div>
                      <p className="text-xs text-slate-500">Estado</p>
                      <Badge variant="outline" className={`${getStatusBadgeClass(ticket.status)} border mt-1`}>
                        {ticket.status}
                      </Badge>
                    </div>
                    <div>
                      <p className="text-xs text-slate-500">Asignado a</p>
                      <p className="font-medium">{ticket.assigned_to?.name || "Sin asignar"}</p>
                    </div>
                  </div>

                  <Separator />

                  <div>
                    <p className="text-xs text-slate-500 mb-2">Descripción</p>
                    <p className="text-slate-700 whitespace-pre-wrap">{ticket.description}</p>
                  </div>
                </>
              )}
            </CardContent>
          </Card>

          {/* Comments */}
          <Card>
            <CardHeader>
              <CardTitle className="text-lg flex items-center gap-2">
                <MessageSquare className="h-5 w-5" />
                Comentarios ({ticket.comments?.length || 0})
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4 mb-6">
                {ticket.comments?.length > 0 ? (
                  ticket.comments.map((comment) => (
                    <div key={comment.id} className="flex gap-3 p-4 bg-slate-50 rounded-lg">
                      <Avatar className="h-10 w-10 bg-[#0F67B1]">
                        <AvatarFallback className="bg-[#0F67B1] text-white text-xs">
                          {getInitials(comment.user_name)}
                        </AvatarFallback>
                      </Avatar>
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-1">
                          <p className="font-semibold text-slate-900">{comment.user_name}</p>
                          <span className="text-xs text-slate-500">{comment.user_department}</span>
                        </div>
                        <p className="text-slate-700">{comment.content}</p>
                        <p className="text-xs text-slate-400 mt-2">{formatDate(comment.created_at)}</p>
                      </div>
                    </div>
                  ))
                ) : (
                  <p className="text-center text-slate-500 py-4">No hay comentarios</p>
                )}
              </div>

              <form onSubmit={handleAddComment} className="flex gap-3">
                <Input
                  placeholder="Escribe un comentario..."
                  value={newComment}
                  onChange={(e) => setNewComment(e.target.value)}
                  className="flex-1"
                  data-testid="comment-input"
                />
                <Button
                  type="submit"
                  className="bg-[#0F67B1] hover:bg-[#0d5a9c]"
                  disabled={sendingComment || !newComment.trim()}
                  data-testid="send-comment-btn"
                >
                  {sendingComment ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Send className="h-4 w-4" />
                  )}
                </Button>
              </form>
            </CardContent>
          </Card>
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Requester Info */}
          <Card>
            <CardHeader>
              <CardTitle className="text-lg flex items-center gap-2">
                <User className="h-5 w-5" />
                Solicitante
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center gap-3">
                <Avatar className="h-12 w-12 bg-[#0F67B1]">
                  <AvatarFallback className="bg-[#0F67B1] text-white">
                    {getInitials(ticket.created_by?.name || "U")}
                  </AvatarFallback>
                </Avatar>
                <div>
                  <p className="font-semibold">{ticket.created_by?.name}</p>
                  <p className="text-sm text-slate-500 flex items-center gap-1">
                    <Building2 className="h-3 w-3" />
                    {ticket.created_by?.department}
                  </p>
                </div>
              </div>
              <div className="text-sm text-slate-600 flex items-center gap-2">
                <Mail className="h-4 w-4 text-slate-400" />
                {ticket.created_by?.email}
              </div>
            </CardContent>
          </Card>

          {/* Ticket Info */}
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Información</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg">
                <Hash className="h-5 w-5 text-slate-400" />
                <div>
                  <p className="text-xs text-slate-500">No. de Ticket</p>
                  <p className="font-mono font-medium">{ticket.ticket_number}</p>
                </div>
              </div>

              <div className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg">
                <Calendar className="h-5 w-5 text-slate-400" />
                <div>
                  <p className="text-xs text-slate-500">Fecha de Creación</p>
                  <p className="font-medium">{formatDate(ticket.created_at)}</p>
                </div>
              </div>

              <div className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg">
                <Clock className="h-5 w-5 text-slate-400" />
                <div>
                  <p className="text-xs text-slate-500">Última Actualización</p>
                  <p className="font-medium">{formatDate(ticket.updated_at)}</p>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* History */}
          <Card>
            <CardHeader>
              <CardTitle className="text-lg flex items-center gap-2">
                <History className="h-5 w-5" />
                Historial
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ScrollArea className="h-[300px] pr-4">
                <div className="space-y-4">
                  {ticket.history?.map((entry, index) => (
                    <div key={entry.id || index} className="relative pl-6 pb-4 border-l-2 border-slate-200 last:pb-0">
                      <div className="absolute -left-[5px] top-0 w-2 h-2 rounded-full bg-[#0F67B1]"></div>
                      <p className="text-sm font-medium text-slate-900">{entry.action}</p>
                      <p className="text-sm text-slate-600">{entry.details}</p>
                      <p className="text-xs text-slate-400 mt-1">
                        {entry.user_name} • {formatDate(entry.timestamp)}
                      </p>
                    </div>
                  ))}
                </div>
              </ScrollArea>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};

export default TicketDetailPage;
