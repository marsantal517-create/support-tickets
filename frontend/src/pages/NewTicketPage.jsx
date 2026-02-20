import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth, API } from "@/App";
import axios from "axios";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { Switch } from "@/components/ui/switch";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { ArrowLeft, Send, Loader2, Shield, User, Calendar, Clock, Hash } from "lucide-react";
import { toast } from "sonner";

const CATEGORIES = {
  "Incidencia": "Alta",
  "Solicitud de servicio": "Media",
  "Incidencia crítica": "Crítica",
  "Solicitud de acceso": "Media",
  "Cambio": "Media",
  "Problema": "Alta",
  "Alta / Baja / Movimiento": "Baja",
  "Mantenimiento preventivo": "Baja",
  "Otro": "Alta"
};

const NewTicketPage = () => {
  const { user, token, isAdmin } = useAuth();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [sistemasUsers, setSistemasUsers] = useState([]);
  const [adminMode, setAdminMode] = useState(false);
  
  // Check if user is from Sistemas department
  const isSistemas = user?.department === "Sistemas" || isAdmin;
  
  const [formData, setFormData] = useState({
    title: "",
    category: "",
    description: "",
    assigned_to: ""
  });

  const [autoFields, setAutoFields] = useState({
    ticket_number: "TKT-XXXXXX",
    date: new Date().toLocaleDateString("es-MX"),
    time: new Date().toLocaleTimeString("es-MX", { hour: "2-digit", minute: "2-digit" }),
    requester_name: user?.name || "",
    requester_email: user?.email || "",
    requester_department: user?.department || ""
  });

  useEffect(() => {
    if (isSistemas) {
      fetchSistemasUsers();
    }
  }, [isSistemas]);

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

  const getPriority = () => {
    return CATEGORIES[formData.category] || "";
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

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!formData.title || !formData.category || !formData.description) {
      toast.error("Por favor completa todos los campos requeridos");
      return;
    }

    setLoading(true);
    try {
      const payload = {
        title: formData.title,
        category: formData.category,
        description: formData.description,
        assigned_to: formData.assigned_to || null
      };

      const response = await axios.post(`${API}/tickets`, payload, {
        headers: { Authorization: `Bearer ${token}` }
      });

      toast.success(`Ticket ${response.data.ticket_number} creado exitosamente`);
      navigate(`/tickets/${response.data.id}`);
    } catch (error) {
      toast.error(error.response?.data?.detail || "Error al crear ticket");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6 animate-fade-in" data-testid="new-ticket-page">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Button
          variant="ghost"
          size="icon"
          onClick={() => navigate(-1)}
          data-testid="back-btn"
        >
          <ArrowLeft className="h-5 w-5" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold text-slate-900 font-['Chivo']">Nuevo Ticket</h1>
          <p className="text-slate-500">Completa el formulario para crear un nuevo ticket</p>
        </div>
      </div>

      <form onSubmit={handleSubmit}>
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Main Form */}
          <div className="lg:col-span-2 space-y-6">
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Información del Ticket</CardTitle>
                <CardDescription>
                  La prioridad se asigna automáticamente según la categoría
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-5">
                <div className="space-y-2">
                  <Label htmlFor="title" className="text-sm font-medium">
                    Nombre del Ticket <span className="text-red-500">*</span>
                  </Label>
                  <Input
                    id="title"
                    placeholder="Describe brevemente el problema o solicitud"
                    value={formData.title}
                    onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                    data-testid="ticket-title-input"
                    required
                  />
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label className="text-sm font-medium">
                      Categoría <span className="text-red-500">*</span>
                    </Label>
                    <Select
                      value={formData.category}
                      onValueChange={(value) => setFormData({ ...formData, category: value })}
                    >
                      <SelectTrigger data-testid="category-select">
                        <SelectValue placeholder="Selecciona categoría" />
                      </SelectTrigger>
                      <SelectContent>
                        {Object.keys(CATEGORIES).map((cat) => (
                          <SelectItem key={cat} value={cat}>
                            {cat}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>

                  <div className="space-y-2">
                    <Label className="text-sm font-medium">Prioridad (Automática)</Label>
                    <div className="h-10 px-3 flex items-center bg-slate-100 rounded-md border border-slate-200">
                      {getPriority() ? (
                        <Badge
                          variant="outline"
                          className={`${getPriorityBadgeClass(getPriority())} border`}
                        >
                          {getPriority()}
                        </Badge>
                      ) : (
                        <span className="text-slate-400 text-sm">Selecciona categoría</span>
                      )}
                    </div>
                  </div>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="description" className="text-sm font-medium">
                    Descripción <span className="text-red-500">*</span>
                  </Label>
                  <Textarea
                    id="description"
                    placeholder="Proporciona detalles completos del problema o solicitud..."
                    value={formData.description}
                    onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                    className="min-h-[150px]"
                    data-testid="ticket-description-input"
                    required
                  />
                </div>

                {isSistemas && (
                  <div className="space-y-2">
                    <Label className="text-sm font-medium">
                      Asignar a <span className="text-xs text-blue-600">(Solo personal de Sistemas)</span>
                    </Label>
                    <Select
                      value={formData.assigned_to}
                      onValueChange={(value) => setFormData({ ...formData, assigned_to: value })}
                    >
                      <SelectTrigger data-testid="assign-select">
                        <SelectValue placeholder="Sin asignar" />
                      </SelectTrigger>
                      <SelectContent>
                        {sistemasUsers.map((u) => (
                          <SelectItem key={u.id} value={u.id}>
                            {u.name}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Admin Mode Toggle - Solo para Sistemas */}
            {isSistemas && (
              <Card className="border-blue-200 bg-blue-50/50">
                <CardContent className="p-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <Shield className="h-5 w-5 text-blue-600" />
                      <div>
                        <p className="font-medium text-blue-900">Modo Sistemas</p>
                        <p className="text-sm text-blue-700">
                          Habilita edición completa de todos los campos
                        </p>
                      </div>
                    </div>
                    <Switch
                      checked={adminMode}
                      onCheckedChange={setAdminMode}
                      data-testid="admin-mode-switch"
                    />
                  </div>
                </CardContent>
              </Card>
            )}
          </div>

          {/* Sidebar - Auto Fields */}
          <div className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Datos Automáticos</CardTitle>
                <CardDescription>
                  Campos generados por el sistema
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg">
                  <Hash className="h-5 w-5 text-slate-400" />
                  <div>
                    <p className="text-xs text-slate-500">No. de Ticket</p>
                    <p className="font-mono font-medium">{autoFields.ticket_number}</p>
                  </div>
                </div>

                <div className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg">
                  <Calendar className="h-5 w-5 text-slate-400" />
                  <div>
                    <p className="text-xs text-slate-500">Fecha</p>
                    <p className="font-medium">{autoFields.date}</p>
                  </div>
                </div>

                <div className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg">
                  <Clock className="h-5 w-5 text-slate-400" />
                  <div>
                    <p className="text-xs text-slate-500">Hora</p>
                    <p className="font-medium">{autoFields.time}</p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-lg flex items-center gap-2">
                  <User className="h-5 w-5" />
                  Solicitante
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div>
                  <p className="text-xs text-slate-500">Nombre</p>
                  <p className="font-medium">{autoFields.requester_name}</p>
                </div>
                <div>
                  <p className="text-xs text-slate-500">Email</p>
                  <p className="text-sm text-slate-600">{autoFields.requester_email}</p>
                </div>
                <div>
                  <p className="text-xs text-slate-500">Departamento</p>
                  <p className="font-medium">{autoFields.requester_department}</p>
                </div>
              </CardContent>
            </Card>

            <Button
              type="submit"
              className="w-full bg-[#0F67B1] hover:bg-[#0d5a9c] h-12"
              disabled={loading}
              data-testid="submit-ticket-btn"
            >
              {loading ? (
                <>
                  <Loader2 className="h-5 w-5 mr-2 animate-spin" />
                  Creando...
                </>
              ) : (
                <>
                  <Send className="h-5 w-5 mr-2" />
                  Crear Ticket
                </>
              )}
            </Button>
          </div>
        </div>
      </form>
    </div>
  );
};

export default NewTicketPage;
